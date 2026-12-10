# orchestrator

**Termux (Android)**, **Linux**, **macOS** ve **WSL** için saf Python tabanlı, çoklu sağlayıcılı, bütçe korumalı ve modüler yetkili AI ajan orkestratörü.

> **EN:** Lightweight, pure-Python multi-provider AI agent orchestrator for Termux, Linux, macOS, and WSL with live model discovery, role-based teams, budget guard, and opt-in permissions.

---

## Özellikler

- **Çoklu Sağlayıcı ve Anahtar Havuzu:** Resmi **Google Gemini**, **Anthropic Claude**, **OpenAI** ve OpenAI-uyumlu tüm uç noktalar (**OpenRouter**, **DeepSeek**, **Groq**, yerel **Ollama**) desteklenir. Aynı sağlayıcı için birden fazla yedek anahtar eklenebilir (`keys add / list / remove`).
- **Canlı Model Listeleme:** Kurulum sırasında güncel modeller doğrudan sağlayıcı API'sinden çekilir.
- **Rol Tabanlı Takım ve Otomatik Yedekleme:** `commander`, `secretary`, `worker` ve `fallback` rolleri farklı sağlayıcılara atanabilir; kota (`429`) veya hata durumunda otomatik yedeğe geçer.
- **Kişisel Kimlik ve Başlatma Komutu:** Orkestratör adı, hitap şekli, ton (`kısa/samimi/resmi`), dil (`TR/EN`) ve özel terminal komutu (örn. `jarvis`, `nova`) sihirbazla belirlenir.
- **Modüler ve Onaylı Yetkiler (Varsayılan: Sadece Sohbet/Kod):**
  1. **Sohbet ve Kod:** Varsayılan açık (diske dokunmaz).
  2. **Dosya Okuma (`/read`):** İsteğe bağlı, salt okunur.
  3. **Kontrollü Dosya Yazma (`/write`):** İsteğe bağlı, renkli `diff` önizlemesi + `[e/H]` onayı.
  4. **Terminal Komutu (`/run`):** İsteğe bağlı, her komutta onay + yıkıcı komut engeli (`rm -rf`, `chmod -R`, `sudo`, `--force` push vb.).
  5. **GitHub Entegrasyonu (`/gh`):** İsteğe bağlı (`gh` CLI veya PAT); push öncesi `.env`, `*.jks`, `*.pem`, `id_rsa` tespitinde işlemi durdurur.
- **Canlı Akış, Bütçe Kilidi ve SQLite Hafıza:** Kelime kelime akış (`Ctrl+C` güvenli), günlük tahmini USD sınırı, oturum devamı (`resume`), `/summarize` ile özetleme ve `ORCHESTRATOR.md` proje hafızası.

---

## Hızlı Kurulum

~~~bash
git clone https://github.com/ahmetcanata1280-eng/orchestrator.git
cd orchestrator
python3 install.py
~~~

Kurucu izole bir `.venv` oluşturur, 5 adımlı sihirbazı başlatır ve seçtiğin özel komutu `$PREFIX/bin` (Termux) veya `~/.local/bin` (Linux/macOS) altına kurar.

---

## Komutlar

~~~bash
<komutun>                    # Sohbeti baslat
<komutun> resume [id]        # Onceki oturuma devam et
<komutun> doctor             # Sistem ve baglanti teshisi
<komutun> setup              # Kurulum sihirbazini tekrar calistir
<komutun> config permissions # Yetkileri ac/kapat
<komutun> keys list|add|remove
<komutun> export <dosya.json>
<komutun> import <dosya.json>
~~~

Sohbet içi komutlar: `/help`, `/role <rol>`, `/read <dosya>`, `/write <dosya>`, `/run <komut>`, `/gh status|push <mesaj>|logs`, `/budget`, `/summarize`, `/exit`.

---

## Güvenlik ve Sorumluluk

- **Yerel Anahtar Saklama:** API anahtarları yalnızca `~/.config/orchestrator/secrets.json` dosyasında `chmod 600` izniyle saklanır. Sıfır telemetri.
- **Kullanıcı Sorumluluğu:** Tüm API maliyetleri, sağlayıcı kullanım şartlarına (ToS) uyum ve onaylanan dosya/terminal işlemleri kullanıcının sorumluluğundadır.
- **Lisans:** MIT Lisansı ile bağımsız açık kaynak projedir; listelenen yapay zeka şirketleriyle resmi bir bağı yoktur.
