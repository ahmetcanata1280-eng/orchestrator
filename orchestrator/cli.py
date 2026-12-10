import argparse
import getpass
import json
import os
import stat
from pathlib import Path

from . import __version__
from .config import (
    add_provider_key,
    load_config,
    load_secrets,
    remove_provider_key,
    save_config,
)
from .engine import run_chat_loop
from .env import detect_platform_info, get_secrets_path
from .i18n import t
from .memory import MemoryStore
from .providers import PROVIDER_PRESETS, fetch_models
from .wizard import run_wizard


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
    print(f"  [OK] Aktif Yetkiler    : {', '.join(active_perms)}")
    print(f"  [OK] Gunluk Butce      : ${store.today_spend_usd():.5f} / ${cfg['budget']['daily_limit_usd']:.2f}")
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
    parser = argparse.ArgumentParser(prog="orchestrator", description="Multi-provider modular AI orchestrator")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("setup", help="Kurulum sihirbazini calistir")
    sub.add_parser("doctor", help="Sistem ve baglanti teshisi")

    p_res = sub.add_parser("resume", help="Onceki oturumdan devam et")
    p_res.add_argument("session_id", nargs="?", type=int, default=None)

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
    main()
