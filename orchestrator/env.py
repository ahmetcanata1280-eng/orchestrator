import json
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any, Dict


def is_termux() -> bool:
    return bool(os.environ.get("TERMUX_VERSION")) or "com.termux" in os.environ.get("PREFIX", "")


def get_bin_dir() -> Path:
    if is_termux():
        prefix = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")
        return Path(prefix) / "bin"
    return Path.home() / ".local" / "bin"


def get_config_dir() -> Path:
    cfg_dir = Path.home() / ".config" / "orchestrator"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(cfg_dir, 0o700)
    except OSError:
        pass
    return cfg_dir


def get_config_path() -> Path:
    return get_config_dir() / "config.json"


def get_secrets_path() -> Path:
    return get_config_dir() / "secrets.json"


def get_db_path() -> Path:
    return get_config_dir() / "sessions.db"


def secure_write_json(path: Path, data: Dict[str, Any], restricted: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if restricted:
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
    tmp_path.replace(path)
    if restricted:
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def read_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return json.loads(json.dumps(default))
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(default))


def detect_platform_info() -> Dict[str, Any]:
    bin_dir = get_bin_dir()
    path_entries = os.environ.get("PATH", "").split(os.pathsep)
    return {
        "os": platform.system(),
        "machine": platform.machine(),
        "is_termux": is_termux(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "bin_dir": str(bin_dir),
        "bin_in_path": str(bin_dir) in path_entries,
        "config_dir": str(get_config_dir()),
        "has_git": shutil.which("git") is not None,
        "has_gh": shutil.which("gh") is not None,
    }
