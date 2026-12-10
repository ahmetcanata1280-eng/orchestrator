import re
import shutil
import subprocess
from typing import Dict, List, Tuple

SENSITIVE_PATTERNS = [
    r"(^|/)\.env(\.|$)",
    r"\.(jks|keystore|pem|key|p12)$",
    r"(^|/)id_rsa(\.pub)?$",
    r"(^|/)secrets\.json$",
]


def _run(cmd: List[str]) -> Tuple[int, str]:
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode, (res.stdout + "\n" + res.stderr).strip()


def find_sensitive_files() -> List[str]:
    code, out = _run(["git", "status", "--porcelain"])
    if code != 0:
        return []
    hits = []
    for line in out.splitlines():
        path = line[3:].strip()
        for pat in SENSITIVE_PATTERNS:
            if re.search(pat, path):
                hits.append(path)
                break
    return hits


def gh_status(cfg: Dict) -> str:
    if not cfg.get("permissions", {}).get("github"):
        return "Yetki kapali: GitHub entegrasyonu aktif degil."
    _, out = _run(["git", "status", "-sb"])
    return out or "Git reposu bulunamadi."


def gh_safe_push(cfg: Dict, commit_msg: str) -> str:
    if not cfg.get("permissions", {}).get("github"):
        return "Yetki kapali: GitHub entegrasyonu aktif degil."
    hits = find_sensitive_files()
    if hits:
        return f"GUVENLIK KILIDI: Hassas dosya tespit edildi, push durduruldu: {', '.join(hits)}"

    _, diff_stat = _run(["git", "status", "--short"])
    if not diff_stat:
        return "Commit edilecek degisiklik yok."

    print("\n--- GIT DEGISIKLIKLERI ---\n" + diff_stat)
    print(f"Commit mesaji: {commit_msg}")
    ans = input("Stage + Commit + Push yapilsin mi? [e/H]: ").strip().lower()
    if ans not in ("e", "evet", "y", "yes"):
        return "Iptal edildi."

    _run(["git", "add", "-A"])
    c_code, c_out = _run(["git", "commit", "-m", commit_msg])
    if c_code != 0:
        return f"Commit hatasi:\n{c_out}"
    p_code, p_out = _run(["git", "push"])
    return p_out if p_code == 0 else f"Push hatasi:\n{p_out}"


def gh_failed_logs(cfg: Dict) -> str:
    if not cfg.get("permissions", {}).get("github"):
        return "Yetki kapali: GitHub entegrasyonu aktif degil."
    if not shutil.which("gh"):
        return "'gh' CLI kurulu degil. Actions loglari icin gh kurup 'gh auth login' yapin."
    code, out = _run(["gh", "run", "list", "--limit", "1", "--json", "databaseId,conclusion,name"])
    if code != 0:
        return f"gh hatasi: {out}"
    return out
