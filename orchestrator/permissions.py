import difflib
import re
import subprocess
from pathlib import Path
from typing import Dict, Tuple

BLOCKED_PATTERNS = [
    r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f\b",
    r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r\b",
    r"\bchmod\s+-R\b",
    r"\bchown\s+-R\b",
    r"\bsudo\b",
    r"\bmkfs\b",
    r"\bdd\s+if=",
    r"\b(shutdown|reboot|poweroff)\b",
    r"git\s+push\b.*(--force|-f)\b",
    r":\(\)\s*\{",
]


def _confirm(prompt: str) -> bool:
    ans = input(prompt).strip().lower()
    return ans in ("e", "evet", "y", "yes")


def is_blocked_command(cmd: str) -> bool:
    for pat in BLOCKED_PATTERNS:
        if re.search(pat, cmd):
            return True
    return False


def read_file_safe(cfg: Dict, path_str: str) -> Tuple[bool, str]:
    if not cfg.get("permissions", {}).get("file_read"):
        return False, "Yetki kapali: 'file_read' izni aktif degil. Acmak icin: <komut> config permissions"
    p = Path(path_str).expanduser()
    if not p.exists() or not p.is_file():
        return False, f"Dosya bulunamadi: {p}"
    try:
        return True, p.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return False, f"Okuma hatasi: {e}"


def write_file_with_diff(cfg: Dict, path_str: str, new_content: str) -> Tuple[bool, str]:
    if not cfg.get("permissions", {}).get("file_write"):
        return False, "Yetki kapali: 'file_write' izni aktif degil."
    p = Path(path_str).expanduser()
    old_lines = p.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True) if p.exists() else []
    new_lines = new_content.splitlines(keepends=True)

    diff = list(difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{p}", tofile=f"b/{p}"))
    print("\n--- DEGISIKLIK ONIZLEME (DIFF) ---")
    if not diff:
        print("(Degisiklik yok)")
        return False, "Degisiklik yok."
    for line in diff[:120]:
        if line.startswith("+") and not line.startswith("+++"):
            print(f"\033[32m{line}\033[0m", end="")
        elif line.startswith("-") and not line.startswith("---"):
            print(f"\033[31m{line}\033[0m", end="")
        else:
            print(line, end="")
    print("\n----------------------------------")

    if not _confirm(f"'{p}' dosyasina yazilsin mi? [e/H]: "):
        return False, "Kullanici tarafindan iptal edildi."
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(new_content, encoding="utf-8")
    return True, f"Kaydedildi: {p}"


def run_shell_safe(cfg: Dict, cmd: str) -> Tuple[bool, str]:
    if not cfg.get("permissions", {}).get("shell_exec"):
        return False, "Yetki kapali: 'shell_exec' izni aktif degil."
    if is_blocked_command(cmd):
        return False, "ENGELLENDI: Yikici/yetkili sistem komutu cekirdek tarafindan yasaklidir."
    print(f"\n[KOMUT ONAYI] Calistirilacak: {cmd}")
    if not _confirm("Calistirilsin mi? [e/H]: "):
        return False, "Kullanici tarafindan iptal edildi."
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    out = (res.stdout + "\n" + res.stderr).strip()
    return res.returncode == 0, out or f"(cikis kodu: {res.returncode})"
