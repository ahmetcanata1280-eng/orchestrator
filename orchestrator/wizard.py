import getpass
import os
import re
import shutil
import stat
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from .config import (
    add_provider_key,
    load_config,
    load_secrets,
    save_config,
    save_secrets,
)
from .env import detect_platform_info, get_bin_dir
from .i18n import t
from .providers import PROVIDER_PRESETS, fetch_models

CMD_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{1,31}$")


def _ask_yes_no(prompt: str, default: bool = False) -> bool:
    ans = input(prompt).strip().lower()
    if not ans:
        return default
    return ans in ("e", "evet", "y", "yes")


def install_launcher(command_name: str) -> Path:
    bin_dir = get_bin_dir()
    bin_dir.mkdir(parents=True, exist_ok=True)
    launcher = bin_dir / command_name

    project_root = Path(__file__).resolve().parent.parent
    venv_python = project_root / ".venv" / "bin" / "python3"
    python_exec = str(venv_python) if venv_python.exists() else sys.executable

    script = (
        "#!/usr/bin/env sh\n"
        f'export PYTHONPATH="{project_root}${{PYTHONPATH:+:$PYTHONPATH}}"\n'
        f'exec "{python_exec}" -m orchestrator.cli "$@"\n'
    )
    launcher.write_text(script, encoding="utf-8")
    launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return launcher


def run_wizard() -> None:
    cfg = load_config()
    secrets = load_secrets()

    print("\n1) Turkce\n2) English")
    lang_choice = input("Dil / Language [1/2] (default 1): ").strip()
    lang = "en" if lang_choice == "2" else "tr"
    cfg["language"] = lang

    print("\n" + t(lang, "welcome"))
    print("\n" + t(lang, "disclaimer") + "\n")
    if not _ask_yes_no(t(lang, "accept_disclaimer"), default=True):
        print(t(lang, "cancelled"))
        return
    cfg["disclaimer_accepted"] = True

    # 1. Saglayicilar ve API anahtarlari
    print(t(lang, "step_providers"))
    preset_keys = list(PROVIDER_PRESETS.keys())
    live_catalog: List[Tuple[str, str]] = []  # (provider_id, model_id)

    while True:
        print("")
        for idx, pk in enumerate(preset_keys, 1):
            print(f"  {idx}) {PROVIDER_PRESETS[pk]['name']} ({pk})")
        custom_idx = len(preset_keys) + 1
        print(f"  {custom_idx}) Custom OpenAI-Compatible Endpoint")

        raw = input("\n" + t(lang, "choose_provider")).strip().lower()
        if raw in ("b", "d", "done", "q") and secrets.get("providers"):
            break

        if not raw.isdigit():
            continue
        choice = int(raw)
        if 1 <= choice <= len(preset_keys):
            pid = preset_keys[choice - 1]
            ptype = PROVIDER_PRESETS[pid]["type"]
            base_url = PROVIDER_PRESETS[pid]["base_url"]
        elif choice == custom_idx:
            pid = input(t(lang, "custom_provider_id")).strip().lower() or "custom"
            ptype = "openai_compat"
            base_url = input(t(lang, "custom_base_url")).strip()
            if not base_url:
                continue
        else:
            continue

        api_key = getpass.getpass(t(lang, "enter_key")).strip()
        label = input(t(lang, "enter_label")).strip() or "main"
        add_provider_key(pid, ptype, api_key, label=label, base_url=base_url)
        secrets = load_secrets()

        print(t(lang, "fetching_models"))
        models, err = fetch_models(ptype, api_key, base_url)
        if err:
            print("  ! " + t(lang, "models_err", err=err))
        else:
            print("  + " + t(lang, "models_ok", n=len(models)))
            for m in models:
                if (pid, m) not in live_catalog:
                    live_catalog.append((pid, m))

        if not _ask_yes_no(t(lang, "add_another_provider"), default=False):
            break

    if not secrets.get("providers"):
        print(t(lang, "need_one_provider"))
        return

    # 2. Rol dagitimi ve butce
    print(t(lang, "step_roles"))
    if live_catalog:
        print("")
        preview = live_catalog[:40]
        for idx, (pid, mid) in enumerate(preview, 1):
            print(f"  {idx:2d}) [{pid}] {mid}")
        if len(live_catalog) > 40:
            print(f"  ... (+{len(live_catalog) - 40} daha fazla model mevcut; tam adini elle yazabilirsiniz)")

    profile: Dict[str, object] = {}
    for role in ("commander", "secretary", "worker", "fallback"):
        sel = input("\n" + t(lang, "select_role", role=role)).strip()
        if not sel:
            profile[role] = None
            continue
        if sel.isdigit() and 1 <= int(sel) <= len(live_catalog):
            pid, mid = live_catalog[int(sel) - 1]
            profile[role] = {"provider": pid, "model": mid}
        elif ":" in sel:
            pid, mid = sel.split(":", 1)
            profile[role] = {"provider": pid.strip(), "model": mid.strip()}
        else:
            first_pid = next(iter(secrets["providers"].keys()))
            profile[role] = {"provider": first_pid, "model": sel}

    cfg["profiles"][cfg["active_profile"]] = profile

    try:
        budget_in = input("\n" + t(lang, "daily_budget")).strip()
        cfg["budget"]["daily_limit_usd"] = float(budget_in) if budget_in else 1.0
    except ValueError:
        cfg["budget"]["daily_limit_usd"] = 1.0

    try:
        steps_in = input(t(lang, "max_steps")).strip()
        cfg["budget"]["max_steps"] = max(1, int(steps_in)) if steps_in else 5
    except ValueError:
        cfg["budget"]["max_steps"] = 5

    # 3. Moduler yetkiler
    print(t(lang, "step_perms"))
    cfg["permissions"]["chat_code"] = True
    cfg["permissions"]["file_read"] = _ask_yes_no(t(lang, "perm_file_read"), default=False)
    cfg["permissions"]["file_write"] = _ask_yes_no(t(lang, "perm_file_write"), default=False)
    cfg["permissions"]["shell_exec"] = _ask_yes_no(t(lang, "perm_shell_exec"), default=False)
    gh_enabled = _ask_yes_no(t(lang, "perm_github"), default=False)
    cfg["permissions"]["github"] = gh_enabled

    if gh_enabled:
        if shutil.which("gh") and _ask_yes_no(t(lang, "gh_detected"), default=True):
            secrets["github"] = {"mode": "gh_cli", "token": ""}
        else:
            pat = getpass.getpass(t(lang, "gh_pat")).strip()
            secrets["github"] = {"mode": "pat" if pat else "none", "token": pat}
        save_secrets(secrets)

    # 4. Kimlik ve hitap
    print(t(lang, "step_identity"))
    bot_name = input(t(lang, "ask_bot_name")).strip() or "Orchestrator"
    while True:
        cmd_name = input(t(lang, "ask_cmd_name")).strip() or "orchestrator"
        if CMD_PATTERN.match(cmd_name):
            break
        print("  ! " + t(lang, "invalid_cmd"))

    user_title = input(t(lang, "ask_user_title")).strip()
    tone_map = {"1": "concise", "2": "friendly", "3": "formal"}
    tone_choice = input(t(lang, "ask_tone")).strip() or "1"

    cfg["identity"] = {
        "name": bot_name,
        "command": cmd_name,
        "user_title": user_title,
        "tone": tone_map.get(tone_choice, "concise"),
    }

    # 5. Kaydet ve baslatma komutunu olustur
    print(t(lang, "step_finish"))
    save_config(cfg)
    launcher_path = install_launcher(cmd_name)
    print("  + " + t(lang, "cmd_created", path=launcher_path))

    info = detect_platform_info()
    if not info["bin_in_path"]:
        print("\n" + t(lang, "path_warn", bin_dir=info["bin_dir"]))

    print(t(lang, "setup_done", cmd=cmd_name))
