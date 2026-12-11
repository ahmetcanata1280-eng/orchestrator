import argparse
import copy
import getpass
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

from . import __version__
from .config import (
    DEFAULT_CONFIG,
    add_provider_key,
    load_config,
    load_secrets,
    remove_provider_key,
    save_config,
)
from .engine import run_chat_loop, run_oneshot
from .env import detect_platform_info, get_bin_dir, get_secrets_path
from .i18n import t
from .memory import MemoryStore
from .providers import PROVIDER_PRESETS, fetch_models
from .wizard import run_wizard

VALID_ROLES = ("commander", "secretary", "worker", "fallback")
KNOWN_SUBCOMMANDS = {
    "setup",
    "doctor",
    "resume",
    "team",
    "profile",
    "reset",
    "config",
    "keys",
    "export",
    "import",
    "update",
    "-h",
    "--help",
}


def cmd_doctor() -> None:
    cfg = load_config()
    secrets = load_secrets()
    lang = cfg.get("language", "tr")
    info = detect_platform_info()
    store = MemoryStore()

    print(t(lang, "doctor_title"))
    print(f"  [OK] Surum / Version   : {__version__}")
    print(f"  [OK] Ortam / Platform  : {info['os']} ({info['machine']}) | Termux={info['is_termux']}")
    print(f"  [OK] Python            : {info['python_version']}")
    path_tag = "OK" if info["bin_in_path"] else "WARN"
    print(f"  [{path_tag}] Bin & PATH        : {info['bin_dir']} (in_path={info['bin_in_path']})")
    print(f"  [{'OK' if info['has_git'] else 'WARN'}] git               : {info['has_git']}")
    print(f"  [{'OK' if info['has_gh'] else 'INFO'}] gh CLI            : {info['has_gh']}")

    sec_path = get_secrets_path()
    if sec_path.exists():
        mode = stat.S_IMODE(os.stat(sec_path).st_mode)
        sec_tag = "OK" if mode == 0o600 else "WARN"
        print(f"  [{sec_tag}] Secrets izni      : {oct(mode)} ({sec_path})")
    else:
        print("  [INFO] Secrets dosyasi : Henuz olusturulmadi")

    providers = secrets.get("providers", {})
    print(f"  [{'OK' if providers else 'WARN'}] Kayitli Saglayici : {len(providers)}")
    for pid, pdata in providers.items():
        keys = pdata.get("keys", [])
        labels = ", ".join(k["label"] for k in keys)
        print(f"       - {pid} ({pdata.get('type')}): {len(keys)} anahtar [{labels}]")

    perms = cfg.get("permissions", {})
    active_perms = [k for k, v in perms.items() if v]
    print(f"  [OK] Aktif Profil      : {cfg.get('active_profile', 'default')}")
    print(f"  [OK] Aktif Yetkiler    : {', '.join(active_perms)}")
    print(f"  [OK] Gunluk Butce      : ${store.today_spend_usd():.5f} /${cfg['budget']['daily_limit_usd']:.2f}")
    ident = cfg.get("identity", {})
    print(f"  [OK] Kimlik            : {ident.get('name')} | komut='{ident.get('command')}' | hitap='{ident.get('user_title') or '-'}'")


def cmd_keys(args: argparse.Namespace) -> None:
    secrets = load_secrets()
    if args.action == "list":
        providers = secrets.get("providers", {})
        if not providers:
            print("Kayitli API anahtari yok.")
            return
        for pid, pdata in providers.items():
            print(f"[{pid}] ({pdata.get('type')}) -> {pdata.get('base_url')}")
            for k in pdata.get("keys", []):
                masked = (k["key"][:4] + "..." + k["key"][-4:]) if len(k["key"]) > 10 else "(bos/kisa)"
                print(f"   - {k['label']}: {masked}")
    elif args.action == "add":
        pid = args.provider or input("Saglayici (gemini/anthropic/openai/openrouter/deepseek/groq/ollama/custom): ").strip().lower()
        preset = PROVIDER_PRESETS.get(pid)
        ptype = preset["type"] if preset else "openai_compat"
        base_url = preset["base_url"] if preset else input("Base URL: ").strip()
        label = args.label or (input("Etiket (varsayilan: main): ").strip() or "main")
        api_key = getpass.getpass("API Anahtari: ").strip()
        add_provider_key(pid, ptype, api_key, label=label, base_url=base_url)
        models, err = fetch_models(ptype, api_key, base_url)
        if err:
            print(f"Kaydedildi ama canli test uyari verdi: {err}")
        else:
            print(f"Kaydedildi! {len(models)} guncel model dogrulandi.")
    elif args.action == "remove":
        if not args.provider:
            print("Kullanim: keys remove <provider> [--label <etiket>]")
            return
        ok = remove_provider_key(args.provider, args.label)
        print("Silindi." if ok else "Bulunamadi.")


def cmd_team(args: argparse.Namespace) -> None:
    cfg = load_config()
    prof_name = cfg.get("active_profile", "default")
    profile = cfg.setdefault("profiles", {}).setdefault(prof_name, {})

    if args.action == "list":
        print(f"=== Takim / Team (Profil: {prof_name}) ===")
        for role in VALID_ROLES:
            item = profile.get(role)
            if item and item.get("provider") and item.get("model"):
                print(f"  - {role:10s}: [{item['provider']}] {item['model']}")
            else:
                print(f"  - {role:10s}: (atanmamis / unset)")
    elif args.action == "set":
        if not args.role or args.role not in VALID_ROLES or not args.target:
            print("Kullanim: team set <commander|secretary|worker|fallback> <provider:model>")
            return
        if ":" not in args.target:
            print("Hedef 'provider:model' formatinda olmali (orn. gemini:gemini-2.5-flash).")
            return
        pid, mid = args.target.split(":", 1)
        profile[args.role] = {"provider": pid.strip(), "model": mid.strip()}
        save_config(cfg)
        print(f"Guncellendi: {args.role} -> [{pid.strip()}] {mid.strip()}")
    elif args.action == "remove":
        if not args.role or args.role not in VALID_ROLES:
            print("Kullanim: team remove <commander|secretary|worker|fallback>")
            return
        profile[args.role] = None
        save_config(cfg)
        print(f"Rol temizlendi: {args.role}")
    elif args.action == "reset":
        ans = input(f"'{prof_name}' profilindeki tum takim rolleri silinsin mi? [e/H]: ").strip().lower()
        if ans not in ("e", "evet", "y", "yes"):
            print("Iptal edildi.")
            return
        for role in VALID_ROLES:
            profile[role] = None
        save_config(cfg)
        print("Takim sifirlandi. Yeni kurulum icin 'setup' veya 'team set' kullanabilirsiniz.")


def cmd_profile(args: argparse.Namespace) -> None:
    cfg = load_config()
    profiles = cfg.setdefault("profiles", {})
    active = cfg.get("active_profile", "default")

    if args.action == "list":
        print("=== Profiller / Profiles ===")
        for name in profiles:
            mark = "*" if name == active else " "
            print(f"  {mark} {name}")
    elif args.action == "create":
        if not args.name:
            print("Kullanim: profile create <ad>")
            return
        if args.name in profiles:
            print(f"'{args.name}' profili zaten var.")
            return
        profiles[args.name] = {r: None for r in VALID_ROLES}
        cfg["active_profile"] = args.name
        save_config(cfg)
        print(f"Profil olusturuldu ve aktif edildi: {args.name} (roller icin 'team set' kullanin)")
    elif args.action == "use":
        if not args.name or args.name not in profiles:
            print(f"Profil bulunamadi. Mevcutlar: {', '.join(profiles.keys())}")
            return
        cfg["active_profile"] = args.name
        save_config(cfg)
        print(f"Aktif profil degistirildi: {args.name}")
    elif args.action == "delete":
        if not args.name or args.name == "default":
            print("'default' profili silinemez.")
            return
        if args.name not in profiles:
            print("Profil bulunamadi.")
            return
        del profiles[args.name]
        if active == args.name:
            cfg["active_profile"] = "default"
        save_config(cfg)
        print(f"Profil silindi: {args.name}")


def cmd_update() -> None:
    root = Path(__file__).resolve().parent.parent
    print(f"Guncelleme kontrol ediliyor ({root})...")
    res = subprocess.run(["git", "-C", str(root), "pull", "--ff-only"], capture_output=True, text=True)
    out = (res.stdout + "\n" + res.stderr).strip()
    print(out or "Tamamlandi.")


def cmd_reset(wipe_all: bool) -> None:
    cfg = load_config()
    cmd_name = cfg.get("identity", {}).get("command", "orchestrator")
    prompt = (
        "DIKKAT: Tum ayarlar, takim, API anahtarlari (secrets.json) ve baslatma komutu silinecek. Emin misiniz? [e/H]: "
        if wipe_all
        else "Ayarlar ve takim sifirlanacak (API anahtarlari korunur). Emin misiniz? [e/H]: "
    )
    ans = input(prompt).strip().lower()
    if ans not in ("e", "evet", "y", "yes"):
        print("Iptal edildi.")
        return

    save_config(copy.deepcopy(DEFAULT_CONFIG))
    if wipe_all:
        sec = get_secrets_path()
        if sec.exists():
            sec.unlink()
        launcher = get_bin_dir() / cmd_name
        if launcher.exists():
            launcher.unlink()
        print("Tam sifirlama tamamlandi (ayarlar, anahtarlar ve baslatma komutu silindi).")
    else:
        print("Ayarlar ve takim sifirlandi. Yeniden kurmak icin 'setup' calistirin.")


def cmd_config_permissions() -> None:
    cfg = load_config()
    perms = cfg["permissions"]
    print("=== Moduler Yetki Ayarlari ===")
    for key in ("file_read", "file_write", "shell_exec", "github"):
        cur = "ACIK" if perms.get(key) else "KAPALI"
        ans = input(f"  {key} (su an {cur}) -> Acilsin mi? [e/h/Enter=degistirme]: ").strip().lower()
        if ans in ("e", "evet", "y", "yes"):
            perms[key] = True
        elif ans in ("h", "hayir", "n", "no"):
            perms[key] = False
    save_config(cfg)
    print("Yetkiler guncellendi.")


def cmd_export(path_str: str) -> None:
    cfg = load_config()
    out = Path(path_str)
    out.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Ayarlar disari aktarildi (API anahtarlari HARIC): {out}")


def cmd_import(path_str: str) -> None:
    src = Path(path_str)
    if not src.exists():
        print(f"Dosya bulunamadi: {src}")
        return
    data = json.loads(src.read_text(encoding="utf-8"))
    save_config(data)
    print(f"Ayarlar iceri aktarildi: {src}")


def main() -> None:
    raw_args = sys.argv[1:]
    has_pipe = not sys.stdin.isatty()

    # Tek satir soru veya pipe (stdin) modu
    if has_pipe or (raw_args and raw_args[0] not in KNOWN_SUBCOMMANDS):
        role = "commander"
        parts = []
        i = 0
        while i < len(raw_args):
            if raw_args[i] in ("-r", "--role") and i + 1 < len(raw_args):
                role = raw_args[i + 1]
                i += 2
            else:
                parts.append(raw_args[i])
                i += 1
        stdin_text = sys.stdin.read().strip() if has_pipe else ""
        prompt = " ".join(parts).strip()
        run_oneshot(prompt, stdin_text=stdin_text, role_name=role)
        return

    parser = argparse.ArgumentParser(prog="orchestrator", description="Multi-provider modular AI orchestrator")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("setup", help="Kurulum sihirbazini calistir")
    sub.add_parser("doctor", help="Sistem ve baglanti teshisi")
    sub.add_parser("update", help="Repodan son surumu cek (git pull)")

    p_res = sub.add_parser("resume", help="Onceki oturumdan devam et")
    p_res.add_argument("session_id", nargs="?", type=int, default=None)

    p_team = sub.add_parser("team", help="Ajan takimini goruntule, duzenle veya sil")
    p_team.add_argument("action", choices=["list", "set", "remove", "reset"])
    p_team.add_argument("role", nargs="?")
    p_team.add_argument("target", nargs="?")

    p_prof = sub.add_parser("profile", help="Takim profillerini yonet")
    p_prof.add_argument("action", choices=["list", "create", "use", "delete"])
    p_prof.add_argument("name", nargs="?")

    p_reset = sub.add_parser("reset", help="Ayarlari veya tum kurulumu sifirla")
    p_reset.add_argument("--all", action="store_true", help="API anahtarlari ve baslatma komutunu da sil")

    p_cfg = sub.add_parser("config", help="Ayarlari duzenle")
    p_cfg.add_argument("section", choices=["permissions"])

    p_keys = sub.add_parser("keys", help="API anahtarlarini yonet")
    p_keys.add_argument("action", choices=["list", "add", "remove"])
    p_keys.add_argument("provider", nargs="?")
    p_keys.add_argument("--label", default=None)

    p_exp = sub.add_parser("export", help="Ayarlari yedekle (anahtarlar haric)")
    p_exp.add_argument("file")

    p_imp = sub.add_parser("import", help="Yedeklenen ayarlari yukle")
    p_imp.add_argument("file")

    args = parser.parse_args()

    if args.command == "setup":
        run_wizard()
    elif args.command == "doctor":
        cmd_doctor()
    elif args.command == "update":
        cmd_update()
    elif args.command == "team":
        cmd_team(args)
    elif args.command == "profile":
        cmd_profile(args)
    elif args.command == "reset":
        cmd_reset(args.all)
    elif args.command == "keys":
        cmd_keys(args)
    elif args.command == "config" and args.section == "permissions":
        cmd_config_permissions()
    elif args.command == "export":
        cmd_export(args.file)
    elif args.command == "import":
        cmd_import(args.file)
    elif args.command == "resume":
        store = MemoryStore()
        sid = args.session_id or store.get_latest_session()
        if not sid:
            print("Kayitli oturum yok, yeni oturum aciliyor.")
            run_chat_loop()
        else:
            run_chat_loop(resume_id=sid)
    else:
        cfg = load_config()
        ident = cfg.get("identity", {})
        if not cfg.get("disclaimer_accepted"):
            print(t(cfg.get("language", "tr"), "not_configured", cmd=ident.get("command", "orchestrator")))
            return
        run_chat_loop()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGorusuruz.")
