# orchestrator

Lightweight, pure-Python multi-provider AI agent orchestrator for **Termux (Android)**, **Linux**, **macOS**, and **WSL**.

[English](#english) | [Türkçe](#türkçe)

---

## English

Build your own **Commander / Secretary / Worker / Fallback** AI team across multiple providers with a 1-minute interactive setup wizard, live model discovery, multi-agent `/mission` loops, Unix pipe (`stdin`) support, custom terminal command, daily budget guard, and opt-in modular permissions.

### Key Features

- **Multi-Provider & Key Pool:** Official API support for **Google Gemini**, **Anthropic Claude**, **OpenAI**, and any **OpenAI-compatible** endpoint (**OpenRouter**, **DeepSeek**, **Groq**, local **Ollama**). Manage multiple providers and backup keys with `keys add | list | remove`.
- **Multi-Agent Mission Mode (`/mission`):** Commander creates a technical plan, Worker implements it, and Commander reviews/iterates up to `max_steps` turns. Output is saved to session so `/write <file>` works immediately.
- **Unix Pipe & One-Shot CLI:** Use directly in shell pipelines without entering interactive chat (`git diff | jarvis "write a commit message"`, `jarvis "explain chmod 600"`).
- **Live Model Discovery & Profiles:** Fetches up-to-date models directly from provider APIs. Switch between teams (`profile create | use | list`) or edit/reset roles (`team list | set | remove | reset`, `reset [--all]`).
- **Custom Identity & Self-Update:** Choose your orchestrator's name, user title, tone (`concise` / `friendly` / `formal`), language (`EN` / `TR`), custom launch command, and update anytime with `<cmd> update`.
- **Modular Opt-In Permissions (Safe by Default):**
  1. **Chat & Code:** Enabled by default (zero disk access).
  2. **File Read (`/read`):** Opt-in, read-only.
  3. **Controlled File Write (`/write`):** Opt-in, colored `diff` preview + explicit confirmation.
  4. **Shell Execution (`/run`):** Opt-in, explicit confirmation + core blocklist (`rm -rf`, `chmod -R`, `sudo`, `--force` push, etc.).
  5. **GitHub Integration (`/gh`):** Opt-in (`gh` CLI or PAT); blocks push if sensitive files (`.env`, `*.jks`, `*.pem`, `id_rsa`, `secrets.json`) are detected.
- **Streaming, Budget Guard & SQLite Memory:** Real-time token streaming (`Ctrl+C` safe), estimated daily USD spend limit, session persistence (`resume`), `/summarize` via Secretary role, and `ORCHESTRATOR.md` project context.

### Quick Start

~~~bash
git clone https://github.com/ahmetcanata1280-eng/orchestrator.git
cd orchestrator
python3 install.py
~~~

### Commands

~~~bash
<cmd>                                  # Start interactive chat
<cmd> "one-shot question"              # Quick non-interactive answer
git diff | <cmd> "commit message"      # Unix pipe (stdin) mode
<cmd> resume [id]                      # Resume previous session
<cmd> doctor                           # System & config diagnostics
<cmd> update                           # Pull latest version from GitHub
<cmd> setup                            # Re-run setup wizard
<cmd> team list|set|remove|reset       # Manage team roles
<cmd> profile list|create|use|delete   # Switch between team profiles
<cmd> reset [--all]                    # Reset config (--all also wipes keys & launcher)
<cmd> config permissions               # Toggle permission modules
<cmd> keys list|add|remove             # Manage API keys
<cmd> export|import <file.json>        # Backup/restore config (excluding keys)
~~~

In-chat commands: `/help`, `/mission <task>`, `/role <name>`, `/read <file>`, `/write <file>`, `/run <cmd>`, `/gh status|push <msg>|logs`, `/budget`, `/summarize`, `/exit`.

### Security & Responsibility

- **Local Key Storage:** Keys are saved strictly locally in `~/.config/orchestrator/secrets.json` (`chmod 600`). Zero telemetry.
- **BYOK & ToS:** Users bring their own official API keys and are solely responsible for API costs, provider Terms of Service (ToS) compliance, and approved file/terminal actions.
- **License:** Independent open-source project under the **MIT License**. Not affiliated with Google, Anthropic, OpenAI, or any other listed provider.

---

## Türkçe

**Termux (Android)**, **Linux**, **macOS** ve **WSL** için saf Python tabanlı, çoklu sağlayıcılı, `/mission` görev döngülü, Unix pipe destekli, bütçe korumalı ve modüler yetkili AI ajan orkestratörü.

### Özellikler

- **Çoklu Sağlayıcı ve Anahtar Havuzu:** Resmi **Google Gemini**, **Anthropic Claude**, **OpenAI** ve OpenAI-uyumlu tüm uç noktalar (**OpenRouter**, **DeepSeek**, **Groq**, yerel **Ollama**) desteklenir.
- **Çoklu Ajan Görev Modu (`/mission`):** Komutan plan çıkarır, İşçi uygular, Komutan denetler (`max_steps` sınırına kadar). Sonuç oturuma kaydedilir; hemen ardından `/write <dosya>` ile diske yazılabilir.
- **Unix Pipe ve Tek Satır Kullanım:** Etkileşimli sohbete girmeden doğrudan terminal akışında çalışır (`git diff | jarvis "commit mesajı yaz"`, `cat hata.log | jarvis "sebebi ne?"`).
- **Canlı Model Listeleme, Profil ve Takım Yönetimi:** Güncel modeller doğrudan API'den çekilir. `profile` komutlarıyla farklı takımlar arasında geçiş yapabilir, `team` ve `reset [--all]` ile rolleri/kurulumu düzenleyip sıfırlayabilirsin.
- **Kişisel Kimlik ve Tek Komutla Güncelleme:** Orkestratör adı, hitap şekli, ton, dil (`TR/EN`), özel başlatma komutu belirlenir; `<komutun> update` ile son sürüm tek komutla çekilir.
- **Modüler ve Onaylı Yetkiler (Varsayılan: Sadece Sohbet/Kod):** `/read`, renkli `diff` + onaylı `/write`, yıkıcı komut engelli `/run` ve hassas dosya kilitli `/gh` entegrasyonu tamamen kullanıcı onayına bağlıdır.
- **Canlı Akış, Bütçe Kilidi ve SQLite Hafıza:** Kelime kelime akış (`Ctrl+C` güvenli), günlük tahmini USD sınırı, oturum devamı (`resume`), `/summarize` ve `ORCHESTRATOR.md` proje hafızası.

### Hızlı Kurulum

~~~bash
git clone https://github.com/ahmetcanata1280-eng/orchestrator.git
cd orchestrator
python3 install.py
~~~

### Komutlar

~~~bash
<komutun>                              # Sohbeti baslat
<komutun> "tek satirlik soru"          # Hizli tek seferlik yanit
git diff | <komutun> "commit mesaji"   # Unix pipe (stdin) modu
<komutun> resume [id]                  # Onceki oturuma devam et
<komutun> doctor                       # Sistem teshisi
<komutun> update                       # Son surumu cek (git pull)
<komutun> setup                        # Kurulum sihirbazini tekrar calistir
<komutun> team list|set|remove|reset   # Takim rollerini yonet
<komutun> profile list|create|use|delete
<komutun> reset [--all]                # Ayarlari (--all ile anahtarlari da) sifirla
<komutun> config permissions           # Yetkileri ac/kapat
<komutun> keys list|add|remove         # API anahtarlarini yonet
<komutun> export|import <dosya.json>   # Ayarlari yedekle/yukle (anahtarlar haric)
~~~

### Güvenlik ve Sorumluluk

- **Yerel Anahtar Saklama:** API anahtarları yalnızca `~/.config/orchestrator/secrets.json` dosyasında `chmod 600` izniyle saklanır. Sıfır telemetri.
- **Kullanıcı Sorumluluğu:** Tüm API maliyetleri, sağlayıcı kullanım şartlarına (ToS) uyum ve onaylanan dosya/terminal işlemleri kullanıcının sorumluluğundadır.
- **Lisans:** MIT Lisansı ile bağımsız açık kaynak projedir; listelenen yapay zeka şirketleriyle resmi bir bağı yoktur.
