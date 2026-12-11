import os
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, Optional

from . import __version__


def _git_branch() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=0.3,
        )
        if res.returncode == 0:
            br = res.stdout.strip()
            if br and br != "HEAD":
                return br
    except Exception:
        pass
    return ""


def _fmt_model(slot: Optional[Dict[str, Any]]) -> str:
    if not isinstance(slot, dict) or not slot.get("model"):
        return "-"
    prov = slot.get("provider", "")
    model = slot.get("model", "")
    return f"{prov}/{model}" if prov else model


def _clip(text: str, limit: int) -> str:
    if limit <= 1:
        return text[:1]
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def render_startup_banner(
    cfg: Dict[str, Any],
    spent_usd: float,
    session_id: int,
    animate: bool = True,
) -> None:
    if not sys.stdout.isatty():
        return

    no_color = bool(os.environ.get("NO_COLOR"))
    esc = chr(27) + "["
    R = "" if no_color else esc + "0m"
    B = "" if no_color else esc + "1m"
    DIM = "" if no_color else esc + "2m"
    C1 = "" if no_color else esc + "38;5;51m"
    C2 = "" if no_color else esc + "38;5;45m"
    C3 = "" if no_color else esc + "38;5;39m"
    C4 = "" if no_color else esc + "38;5;99m"
    GRN = "" if no_color else esc + "38;5;46m"
    YLW = "" if no_color else esc + "38;5;220m"
    RED = "" if no_color else esc + "38;5;196m"
    GRY = "" if no_color else esc + "38;5;242m"
    WHT = "" if no_color else esc + "38;5;255m"

    bs = chr(92)
    cols = shutil.get_terminal_size((44, 24)).columns
    w = max(36, min(cols - 3, 54))
    inner = w - 2
    max_val = max(10, inner - 9)

    logo = [
        (C1, "   ____   ___   _____  __ __"),
        (C2, f"  / __ {bs} / _ {bs} / ___/ / // /"),
        (C3, " / /_/ // , _// /__  / _  / "),
        (C4, f" {bs}____//_/|_| {bs}___/ /_//_/  "),
    ]

    print()
    for col, line in logo:
        pad = 1 + max(0, (w - len(line)) // 2)
        print(" " * pad + col + B + line + R)
        if animate:
            time.sleep(0.03)

    ident = cfg.get("identity", {})
    bot_name = ident.get("name", "Orchestrator")
    sub_name = " ".join(bot_name.upper())
    sub = f"◈ {sub_name} ◈"
    if len(sub) > w:
        sub = f"◈ {bot_name.upper()} ◈"
    print(" " * (1 + max(0, (w - len(sub)) // 2)) + C2 + sub + R)
    print()

    def row(label: str, val_plain: str, val_col: str) -> str:
        space = max(1, inner - 8 - len(val_plain))
        return f" {C4}│{R} {C3}{B}{label:<6}{R} {val_col}" + (" " * space) + f"{C4}│{R}"

    prof = cfg.get("active_profile", "default")
    slots = cfg.get("profiles", {}).get(prof, {})
    top_title = _clip(f" v{__version__} • {prof} • #{session_id} ", inner - 3)
    bar_len = max(0, inner - len(top_title) - 2)
    print(f" {C4}╭──{C1}{B}{top_title}{C4}" + ("─" * bar_len) + f"╮{R}")

    for lbl, key, col in (("CMD", "commander", WHT), ("WRK", "worker", WHT), ("FBK", "fallback", GRY)):
        val = _clip(_fmt_model(slots.get(key)), max_val)
        print(row(lbl, val, f"{col}{val}{R}"))

    print(f" {C4}├" + ("─" * inner) + f"┤{R}")

    limit = float(cfg.get("budget", {}).get("daily_limit_usd", 1.0) or 1.0)
    ratio = min(1.0, max(0.0, spent_usd / limit)) if limit > 0 else 0.0
    bar_w = 10
    filled = int(round(ratio * bar_w))
    b_col = RED if ratio >= 0.85 else (YLW if ratio >= 0.5 else GRN)
    bar_plain = ("━" * filled) + ("─" * (bar_w - filled))
    bar_col = f"{b_col}" + ("━" * filled) + f"{GRY}" + ("─" * (bar_w - filled)) + R
    amt_plain = f"${spent_usd:.3f}/${limit:.2f}"
    b_plain = _clip(f"{bar_plain} {amt_plain}", max_val)
    if len(f"{bar_plain} {amt_plain}") <= max_val:
        b_disp = f"{bar_col} {WHT}${spent_usd:.3f}{GRY}/${limit:.2f}{R}"
    else:
        b_plain = _clip(amt_plain, max_val)
        b_disp = f"{WHT}{b_plain}{R}"
    print(row("BUDGET", b_plain, b_disp))

    perms = cfg.get("permissions", {})
    fr = bool(perms.get("file_read"))
    fw = bool(perms.get("file_write"))
    fs_txt = "FS:rw" if (fr and fw) else ("FS:ro" if fr else ("FS:wo" if fw else "FS:off"))
    fs_col = YLW if (fr or fw) else GRY
    sh_on = bool(perms.get("shell_exec"))
    gh_on = bool(perms.get("github"))
    sh_txt, sh_col = ("SH:on", GRN) if sh_on else ("SH:off", GRY)
    gh_txt, gh_col = ("GH:on", GRN) if gh_on else ("GH:off", GRY)
    p_plain = f"{fs_txt}  {sh_txt}  {gh_txt}"
    p_disp = f"{fs_col}{fs_txt}{R}  {sh_col}{sh_txt}{R}  {gh_col}{gh_txt}{R}"
    print(row("PERMS", p_plain, p_disp))

    cwd = os.getcwd().replace(os.path.expanduser("~"), "~")
    br = _git_branch()
    path_str = f"{cwd} ({br})" if br else cwd
    if len(path_str) > max_val:
        path_str = "…" + path_str[-(max_val - 1):]
    print(row("PATH", path_str, f"{C2}{path_str}{R}"))

    print(f" {C4}╰" + ("─" * inner) + f"╯{R}")
    title = f" {ident["user_title"]}" if ident.get("user_title") else ""
    print(f" {DIM}Hos geldin{title}! /mission • /role • /budget • /help{R}")
    print()
