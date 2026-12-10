import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .env import get_config_dir, get_db_path, read_json, secure_write_json

DEFAULT_PRICES = {
    "_default": {"in_per_1m": 0.50, "out_per_1m": 1.50},
    "gemini": {"in_per_1m": 0.15, "out_per_1m": 0.60},
    "claude": {"in_per_1m": 3.00, "out_per_1m": 15.00},
    "gpt-4o-mini": {"in_per_1m": 0.15, "out_per_1m": 0.60},
    "deepseek": {"in_per_1m": 0.27, "out_per_1m": 1.10},
    "ollama": {"in_per_1m": 0.0, "out_per_1m": 0.0},
}


def get_prices() -> Dict[str, Dict[str, float]]:
    path = get_config_dir() / "prices.json"
    if not path.exists():
        secure_write_json(path, DEFAULT_PRICES, restricted=False)
    return read_json(path, DEFAULT_PRICES)


def estimate_cost_usd(provider: str, model: str, in_tokens: int, out_tokens: int) -> float:
    prices = get_prices()
    key = "_default"
    low_m = model.lower()
    low_p = provider.lower()
    if low_p == "ollama":
        return 0.0
    for k in prices:
        if k != "_default" and (k in low_m or k in low_p):
            key = k
            break
    rate = prices.get(key, prices["_default"])
    return (in_tokens / 1_000_000) * rate["in_per_1m"] + (out_tokens / 1_000_000) * rate["out_per_1m"]


def read_project_memory() -> str:
    p = Path.cwd() / "ORCHESTRATOR.md"
    if p.exists() and p.is_file():
        try:
            return p.read_text(encoding="utf-8")[:6000]
        except OSError:
            return ""
    return ""


class MemoryStore:
    def __init__(self) -> None:
        self.conn = sqlite3.connect(str(get_db_path()))
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                created_at TEXT,
                updated_at TEXT
            )"""
        )
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                role TEXT,
                content TEXT,
                created_at TEXT
            )"""
        )
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day TEXT,
                provider TEXT,
                model TEXT,
                in_tokens INTEGER,
                out_tokens INTEGER,
                cost_usd REAL
            )"""
        )
        self.conn.commit()

    def create_session(self, title: str = "Yeni Oturum") -> int:
        now = datetime.now().isoformat(timespec="seconds")
        cur = self.conn.execute(
            "INSERT INTO sessions (title, created_at, updated_at) VALUES (?, ?, ?)",
            (title, now, now),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def get_latest_session(self) -> Optional[int]:
        row = self.conn.execute("SELECT id FROM sessions ORDER BY updated_at DESC LIMIT 1").fetchone()
        return int(row[0]) if row else None

    def list_sessions(self, limit: int = 10) -> List[Tuple[int, str, str]]:
        return self.conn.execute(
            "SELECT id, title, updated_at FROM sessions ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    def add_message(self, session_id: int, role: str, content: str) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        self.conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, now),
        )
        self.conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
        self.conn.commit()

    def get_messages(self, session_id: int, limit: int = 30) -> List[Dict[str, str]]:
        rows = self.conn.execute(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
        rows.reverse()
        return [{"role": r, "content": c} for r, c in rows]

    def replace_with_summary(self, session_id: int, summary: str, keep_last: int = 4) -> None:
        msgs = self.get_messages(session_id, limit=200)
        tail = msgs[-keep_last:] if len(msgs) > keep_last else msgs
        self.conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        self.add_message(session_id, "user", f"[Ozetlenen Onceki Baglam]\n{summary}")
        for m in tail:
            self.add_message(session_id, m["role"], m["content"])

    def log_usage(self, provider: str, model: str, in_tok: int, out_tok: int) -> float:
        cost = estimate_cost_usd(provider, model, in_tok, out_tok)
        self.conn.execute(
            "INSERT INTO usage_logs (day, provider, model, in_tokens, out_tokens, cost_usd) VALUES (?, ?, ?, ?, ?, ?)",
            (date.today().isoformat(), provider, model, in_tok, out_tok, cost),
        )
        self.conn.commit()
        return cost

    def today_spend_usd(self) -> float:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(cost_usd), 0.0) FROM usage_logs WHERE day = ?",
            (date.today().isoformat(),),
        ).fetchone()
        return float(row[0]) if row else 0.0
