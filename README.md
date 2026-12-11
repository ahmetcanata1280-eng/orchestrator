# orchestrator

Lightweight, pure-Python multi-provider AI agent orchestrator for **Termux (Android)**, **Linux**, **macOS**, and **WSL**.

[English](#english) | [Türkçe](#türkçe)

---

## English

Build your own **Commander / Secretary / Worker / Fallback** AI team across multiple providers with a 1-minute interactive setup wizard, live model discovery, custom terminal command, daily budget guard, and opt-in modular permissions.

### Key Features

- **Multi-Provider & Key Pool:** Official API support for **Google Gemini**, **Anthropic Claude**, **OpenAI**, and any **OpenAI-compatible** endpoint (**OpenRouter**, **DeepSeek**, **Groq**, local **Ollama**). Manage multiple providers and backup keys with `keys add | list | remove`.
- **Live Model Discovery:** Fetches up-to-date models directly from each provider's API during setup—no hardcoded lists.
- **Role-Based Team & Easy Management:** Assign different models/providers to `commander`, `secretary`, `worker`, and `fallback`. Edit, clear, or reset your team anytime with `team list | set | remove | reset` or `reset [--all]`.
- **Custom Identity & Launcher:** Choose your orchestrator's name, how it addresses you, tone (`concise` / `friendly` / `formal`), language (`EN` / `TR`), and custom launch command (e.g. `jarvis`, `nova`).
- **Modular Opt-In Permissions (Safe by Default):**
  1. **Chat & Code:** Enabled by default (zero disk access).
  2. **File Read (`/read`):** Opt-in, read-only.
  3. **Controlled File Write (`/write`):** Opt-in, colored `diff` preview + explicit confirmation.
  4. **Shell Execution (`/run`):** Opt-in, explicit confirmation + core blocklist (`rm -rf`, `chmod -R`, `sudo`, `--force` push, etc.).
  5. **GitHub Integration (`/gh`):** Opt-in (`gh` CLI or PAT); blocks push if sensitive files (`.env`, `*.jks`, `*.pem`, `id_rsa`, `secrets.json`) are detected.
- **Streaming, Budget Guard & SQLite Memory:** Real-time token streaming (`Ctrl+C` safe), estimated daily USD spend limit, session persistence (`resume`), `/summarize` via Secretary role, and `ORCHESTRATOR.md` project context.
- **Zero Heavy Dependencies:** Isolated `.venv` using Python's standard library—no Rust/C build failures on Termux or PEP 668 conflicts on modern Linux.

### Quick Start

~~~bash
git clone https://github.com/ahmetcanata1280-eng/orchestrator.git
cd orchestrator
python3 install.py
~~~

### Commands

~~~bash
<cmd>                                  # Start interactive chat
<cmd> resume [id]                      # Resume previous session
<cmd> doctor                           # System & config diagnostics
<cmd> setup                            # Re-run setup wizard
<cmd> team list                        # Show current team roles
<cmd> team set <role> <provider:model> # Change a single role
<cmd> team remove <role>               # Clear a single role
<cmd> team reset                       # Clear all team roles
<cmd> reset [--all]                    # Reset config (--all also wipes keys & launcher)
<cmd> config permissions               # Toggle permission modules
<cmd> keys list|add|remove             # Manage API keys
<cmd> export|import <file.json>        # Backup/restore config (excluding keys)
~~~

In-chat commands: `/help`, `/role <name>`, `/read <file>`, `/write <file>`, `/run <cmd>`, `/gh status|push <msg>|logs`, `/budget`, `/summarize`, `/exit`.

### Security & Responsibility

- **Local Key Storage:** Keys are saved strictly locally in `~/.config/orchestrator/secrets.json` (`chmod 600`). Zero telemetry.
- **BYOK & ToS:** Users bring their own official API keys and are solely responsible for API costs, provider Terms of Service (ToS) compliance, and approved file/terminal actions.
- **License:** Independent open-source project under the **MIT License**. Not affiliated with Google, Anthropic, OpenAI, or any other listed provider.

---

## Türkçe

**Termux (Android)**, **Linux**, **macOS** ve **WSL** için saf Python tabanlı, çoklu sağlayıcılı, bütçe korumalı ve modüler yetkili AI ajan orkestratörü.

### Özellikler

- **Çoklu Sağlayıcı ve Anahtar Havuzu:** Resmi **Google Gemini**, **Anthropic Claude**, **OpenAI** ve OpenAI-uyumlu tüm uç noktalar (**OpenRouter**, **DeepSeek**, **Groq**, yerel **Ollama**) desteklenir. `keys add | list | remove` ile birden fazla sağlayıcı ve yedek anahtar yönetilebilir.
- **Canlı Model Listeleme:** Kurulum sırasında güncel modeller doğrudan sağlayıcı API'sinden çekilir.
- **Rol Tabanlı Takım ve Kolay Yönetim:** `commander`, `secretary`, `worker` ve `fallback` rolleri farklı sağlayıcılara atanabilir. Yanlış ayarlanan tek bir rolü değiştirmek, silmek veya tüm takımı/kurulumu sıfırlamak için `team list | set | remove | reset` ve `reset [--all]` komutları kullanılır.
- **Kişisel Kimlik ve Başlatma Komutu:** Orkestratör adı, hitap şekli, ton (`kısa/samimi/resmi`), dil (`TR/EN`) ve özel terminal komutu (örn. `jarvis`, `nova`) sihirbazla belirlenir.
- **Modüler ve Onaylı Yetkiler (Varsayılan: Sadece Sohbet/Kod):**
  1. **Sohbet ve Kod:** Varsayılan açık (diske dokunmaz).
  2. **Dosya Okuma (`/read`):** İsteğe bağlı, salt okunur.
  3. **Kontrollü Dosya Yazma (`/write`):** İsteğe bağlı, renkli `diff` önizlemesi + onaylı.
  4. **Terminal Komutu (`/run`):** İsteğe bağlı, onaylı + yıkıcı komut engelli (`rm -rf`, `chmod -R`, `sudo`, `--force` push vb.).
  5. **GitHub Entegrasyonu (`/gh`):** İsteğe bağlı (`gh` CLI veya PAT); push öncesi `.env`, `*.jks`, `*.pem`, `id_rsa` tespitinde işlemi durdurur.
- **Canlı Akış, Bütçe Kilidi ve SQLite Hafıza:** Kelime kelime akış (`Ctrl+C` güvenli), günlük tahmini USD sınırı, oturum devamı (`resume`), `/summarize` ile özetleme ve `ORCHESTRATOR.md` proje hafızası.

### Hızlı Kurulum

~~~bash
git clone https://github.com/ahmetcanata1280-eng/orchestrator.git
cd orchestrator
python3 install.py
~~~

### Komutlar

~~~bash
<komutun>                                  # Sohbeti baslat
<komutun> resume [id]                      # Onceki oturuma devam et
<komutun> doctor                           # Sistem teshisi
<komutun> setup                            # Kurulum sihirbazini tekrar calistir
<komutun> team list                        # Mevcut takimi goster
<komutun> team set <rol> <saglayici:model> # Tek bir rolu degistir
<komutun> team remove <rol>                # Tek bir rolu sil
<komutun> team reset                       # Tum takimi sifirla
<komutun> reset [--all]                    # Ayarlari (--all ile anahtarlari da) sifirla
<komutun> config permissions               # Yetkileri ac/kapat
<komutun> keys list|add|remove             # API anahtarlarini yonet
<komutun> export|import <dosya.json>       # Ayarlari yedekle/yukle (anahtarlar haric)
~~~

### Güvenlik ve Sorumluluk

- **Yerel Anahtar Saklama:** API anahtarları yalnızca `~/.config/orchestrator/secrets.json` dosyasında `chmod 600` izniyle saklanır. Sıfır telemetri.
- **Kullanıcı Sorumluluğu:** Tüm API maliyetleri, sağlayıcı kullanım şartlarına (ToS) uyum ve onaylanan dosya/terminal işlemleri kullanıcının sorumluluğundadır.
- **Lisans:** MIT Lisansı ile bağımsız açık kaynak projedir; listelenen yapay zeka şirketleriyle resmi bir bağı yoktur.
