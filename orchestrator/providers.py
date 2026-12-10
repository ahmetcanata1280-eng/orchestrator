import json
import urllib.error
import urllib.request
from typing import Dict, Iterator, List, Optional, Tuple

PROVIDER_PRESETS: Dict[str, Dict[str, str]] = {
    "gemini": {
        "name": "Google Gemini",
        "type": "gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
    },
    "anthropic": {
        "name": "Anthropic Claude",
        "type": "anthropic",
        "base_url": "https://api.anthropic.com/v1",
    },
    "openai": {
        "name": "OpenAI",
        "type": "openai",
        "base_url": "https://api.openai.com/v1",
    },
    "openrouter": {
        "name": "OpenRouter",
        "type": "openai_compat",
        "base_url": "https://openrouter.ai/api/v1",
    },
    "deepseek": {
        "name": "DeepSeek",
        "type": "openai_compat",
        "base_url": "https://api.deepseek.com/v1",
    },
    "groq": {
        "name": "Groq",
        "type": "openai_compat",
        "base_url": "https://api.groq.com/openai/v1",
    },
    "ollama": {
        "name": "Ollama (Local)",
        "type": "openai_compat",
        "base_url": "http://127.0.0.1:11434/v1",
    },
}

USER_AGENT = "orchestrator-cli/0.1"


class ProviderError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _http_get_json(url: str, headers: Dict[str, str], timeout: int = 15) -> Tuple[Optional[dict], Optional[str]]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "ignore")), None
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return None, "HTTP 401: API anahtari gecersiz veya yetkisiz."
        if e.code == 403:
            return None, "HTTP 403: Erisim izni yok."
        if e.code == 429:
            return None, "HTTP 429: Kota/hiz sinirina ulasildi."
        return None, f"HTTP {e.code}: Saglayici hata dondurdu."
    except urllib.error.URLError as e:
        return None, f"Baglanti hatasi: {e.reason}"
    except TimeoutError:
        return None, "Zaman asimi: Saglayici yanit vermedi."
    except Exception as e:
        return None, f"Beklenmeyen hata: {e}"


def fetch_models(provider_type: str, api_key: str, base_url: str) -> Tuple[List[str], Optional[str]]:
    base = base_url.rstrip("/")
    if provider_type == "gemini":
        data, err = _http_get_json(f"{base}/models?key={api_key}", {})
        if err or not data:
            return [], err
        models = [
            m.get("name", "").replace("models/", "")
            for m in data.get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
        ]
        return sorted([m for m in models if m]), None

    if provider_type == "anthropic":
        headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
        data, err = _http_get_json(f"{base}/models", headers)
        if err or not data:
            return [], err
        return sorted([m["id"] for m in data.get("data", []) if "id" in m]), None

    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    data, err = _http_get_json(f"{base}/models", headers)
    if err or not data:
        return [], err
    return sorted([m["id"] for m in data.get("data", []) if "id" in m]), None


def stream_chat(
    provider_type: str,
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    messages: List[Dict[str, str]],
    timeout: int = 90,
) -> Iterator[str]:
    base = base_url.rstrip("/")
    headers = {"User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "text/event-stream"}

    if provider_type == "gemini":
        url = f"{base}/models/{model}:streamGenerateContent?alt=sse&key={api_key}"
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        payload = {"contents": contents}
        if system_prompt:
            payload["system_instruction"] = {"parts": [{"text": system_prompt}]}
    elif provider_type == "anthropic":
        url = f"{base}/messages"
        headers["x-api-key"] = api_key
        headers["anthropic-version"] = "2023-06-01"
        payload = {
            "model": model,
            "max_tokens": 4096,
            "system": system_prompt,
            "messages": messages,
            "stream": True,
        }
    else:
        url = f"{base}/chat/completions"
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        full_msgs = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
        payload = {"model": model, "messages": full_msgs, "stream": True}

    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", "ignore").strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if not data_str or data_str == "[DONE]":
                    continue
                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                if provider_type == "gemini":
                    for cand in chunk.get("candidates", []):
                        for part in cand.get("content", {}).get("parts", []):
                            if "text" in part:
                                yield part["text"]
                elif provider_type == "anthropic":
                    if chunk.get("type") == "content_block_delta":
                        txt = chunk.get("delta", {}).get("text", "")
                        if txt:
                            yield txt
                else:
                    for choice in chunk.get("choices", []):
                        txt = choice.get("delta", {}).get("content", "")
                        if txt:
                            yield txt
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")[:200]
        raise ProviderError(f"HTTP {e.code}: {body}", status_code=e.code)
    except urllib.error.URLError as e:
        raise ProviderError(f"Baglanti hatasi: {e.reason}")
