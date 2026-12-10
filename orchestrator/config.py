import copy
from typing import Any, Dict, List, Optional
from .env import get_config_path, get_secrets_path, read_json, secure_write_json

DEFAULT_CONFIG: Dict[str, Any] = {
    "language": "tr",
    "identity": {
        "name": "Orchestrator",
        "command": "orchestrator",
        "user_title": "",
        "tone": "concise",  # concise | friendly | formal
    },
    "budget": {
        "daily_limit_usd": 1.0,
        "max_steps": 5,
    },
    "permissions": {
        "chat_code": True,
        "file_read": False,
        "file_write": False,
        "shell_exec": False,
        "github": False,
    },
    "active_profile": "default",
    "profiles": {
        "default": {
            "commander": None,  # {"provider": "...", "model": "..."}
            "secretary": None,
            "worker": None,
            "fallback": None,
        }
    },
    "disclaimer_accepted": False,
}

DEFAULT_SECRETS: Dict[str, Any] = {
    "providers": {},
    "github": {
        "mode": "none",  # none | gh_cli | pat
        "token": "",
    },
}


def load_config() -> Dict[str, Any]:
    data = read_json(get_config_path(), DEFAULT_CONFIG)
    merged = copy.deepcopy(DEFAULT_CONFIG)
    for k, v in data.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k].update(v)
        else:
            merged[k] = v
    return merged


def save_config(cfg: Dict[str, Any]) -> None:
    secure_write_json(get_config_path(), cfg, restricted=False)


def load_secrets() -> Dict[str, Any]:
    data = read_json(get_secrets_path(), DEFAULT_SECRETS)
    merged = copy.deepcopy(DEFAULT_SECRETS)
    merged.update(data)
    return merged


def save_secrets(secrets: Dict[str, Any]) -> None:
    secure_write_json(get_secrets_path(), secrets, restricted=True)


def add_provider_key(
    provider_id: str,
    provider_type: str,
    api_key: str,
    label: str = "main",
    base_url: Optional[str] = None,
) -> None:
    secrets = load_secrets()
    providers = secrets.setdefault("providers", {})
    entry = providers.setdefault(
        provider_id,
        {"type": provider_type, "base_url": base_url or "", "keys": []},
    )
    entry["type"] = provider_type
    if base_url:
        entry["base_url"] = base_url

    keys: List[Dict[str, str]] = entry.setdefault("keys", [])
    for existing in keys:
        if existing["label"] == label:
            existing["key"] = api_key
            break
    else:
        keys.append({"label": label, "key": api_key})

    save_secrets(secrets)


def remove_provider_key(provider_id: str, label: Optional[str] = None) -> bool:
    secrets = load_secrets()
    providers = secrets.get("providers", {})
    if provider_id not in providers:
        return False
    if label is None:
        del providers[provider_id]
    else:
        keys = [k for k in providers[provider_id].get("keys", []) if k["label"] != label]
        if len(keys) == len(providers[provider_id].get("keys", [])):
            return False
        if keys:
            providers[provider_id]["keys"] = keys
        else:
            del providers[provider_id]
    save_secrets(secrets)
    return True
