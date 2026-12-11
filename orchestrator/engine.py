import sys
from typing import Dict, List, Optional, Tuple

from .config import load_config, load_secrets
from .github_ops import gh_failed_logs, gh_safe_push, gh_status
from .memory import MemoryStore, read_project_memory
from .permissions import read_file_safe, run_shell_safe, write_file_with_diff
from .providers import ProviderError, stream_chat


def _build_system_prompt(cfg: Dict, role_name: str) -> str:
    ident = cfg.get("identity", {})
    bot = ident.get("name", "Orchestrator")
    title = ident.get("user_title", "")
    tone = ident.get("tone", "concise")
    lang = cfg.get("language", "tr")

    tone_desc = {
        "concise": "Kisa, net ve dogrudan cevap ver." if lang == "tr" else "Be concise and direct.",
        "friendly": "Samimi ve destekleyici bir dille cevap ver." if lang == "tr" else "Be warm and friendly.",
        "formal": "Resmi ve profesyonel bir dille cevap ver." if lang == "tr" else "Be formal and professional.",
    }.get(tone, "")

    address = f"Kullaniciya '{title}' diye hitap et." if title else ""
    proj_mem = read_project_memory()
    proj_block = f"\n\n[PROJE HAFIZASI - ORCHESTRATOR.md]\n{proj_mem}" if proj_mem else ""

    perms = ", ".join(k for k, v in cfg.get("permissions", {}).items() if v)
    perm_note = (
        f" Aktif yetkiler: {perms}. "
        "Dogrudan komut calistiramazsin ama kullanici /read, /write, /run, /gh veya /mission komutlariyla bu islemleri onayli yapabilir."
    )
    return (
        f"Senin adin {bot}. Su anki gorev rolun: {role_name}. "
        f"{address} {tone_desc}{perm_note}{proj_block}"
    ).strip()


def _resolve_role_targets(cfg: Dict, role_name: str) -> List[Tuple[str, str]]:
    profile = cfg.get("profiles", {}).get(cfg.get("active_profile", "default"), {})
    targets: List[Tuple[str, str]] = []
    for r in (role_name, "commander", "worker", "secretary", "fallback"):
        item = profile.get(r)
        if item and item.get("provider") and item.get("model"):
            pair = (item["provider"], item["model"])
            if pair not in targets:
                targets.append(pair)
    return targets


def call_with_fallback(
    cfg: Dict,
    secrets: Dict,
    store: MemoryStore,
    role_name: str,
    messages: List[Dict[str, str]],
    print_stream: bool = True,
) -> Tuple[Optional[str], str]:
    limit = float(cfg.get("budget", {}).get("daily_limit_usd", 1.0))
    spent = store.today_spend_usd()
    if spent >= limit:
        return None, f"Gunluk tahmini butce sinirina ulasildi (${spent:.4f} /${limit:.2f})."

    targets = _resolve_role_targets(cfg, role_name)
    if not targets:
        return None, "Aktif profilde tanimli model yok. '<komut> setup' calistirin."

    sys_prompt = _build_system_prompt(cfg, role_name)
    providers = secrets.get("providers", {})
    last_err = "Bilinmeyen hata"

    for pid, model in targets:
        pdata = providers.get(pid)
        if not pdata:
            continue
        keys = pdata.get("keys", []) or [{"label": "none", "key": ""}]
        for k_entry in keys:
            collected: List[str] = []
            interrupted = False
            try:
                for token in stream_chat(
                    pdata["type"],
                    pdata["base_url"],
                    k_entry["key"],
                    model,
                    sys_prompt,
                    messages,
                ):
                    collected.append(token)
                    if print_stream:
                        sys.stdout.write(token)
                        sys.stdout.flush()
            except KeyboardInterrupt:
                interrupted = True
                if print_stream:
                    print("\n[Durduruldu - Ctrl+C]")
            except ProviderError as e:
                last_err = f"[{pid}/{k_entry['label']}] {e}"
                if print_stream:
                    print(f"\n! {last_err} -> yedek deneniyor...")
                continue

            text = "".join(collected)
            in_tok = max(1, sum(len(m["content"]) for m in messages) // 4)
            out_tok = max(1, len(text) // 4)
            cost = store.log_usage(pid, model, in_tok, out_tok)
            if print_stream:
                if not interrupted:
                    print("")
                print(f"\033[90m[{role_name}: {pid}/{model} | ~{in_tok}+{out_tok} tok | ~${cost:.5f}]\033[0m")
            return text, ""

    return None, f"Tum saglayici/anahtar denemeleri basarisiz: {last_err}"


def run_oneshot(prompt: str, stdin_text: str = "", role_name: str = "commander") -> None:
    cfg = load_config()
    if not cfg.get("disclaimer_accepted"):
        print("Henuz kurulum yapilmamis. Once 'setup' calistirin.")
        return
    secrets = load_secrets()
    store = MemoryStore()

    if stdin_text and prompt:
        full_content = f"{prompt}\n\n---\n[STDIN]\n{stdin_text[:20000]}"
    elif stdin_text:
        full_content = stdin_text[:20000]
    else:
        full_content = prompt

    _, err = call_with_fallback(
        cfg,
        secrets,
        store,
        role_name,
        [{"role": "user", "content": full_content}],
        print_stream=True,
    )
    if err:
        print(f"Hata: {err}", file=sys.stderr)


def run_mission(cfg: Dict, secrets: Dict, store: MemoryStore, session_id: int, goal: str) -> None:
    max_steps = max(2, int(cfg.get("budget", {}).get("max_steps", 5)))
    print(f"\n\033[33m=== MISSION BASLADI (Maks Tur: {max_steps}) ===\033[0m")

    # 1. Komutan: Planlama
    print("\n\033[36m[Adim 1 - Komutan: Planlama]\033[0m")
    plan_prompt = (
        f"Gorev: {goal}\n"
        "Bu gorevi Isci (worker) ajanin eksiksiz uygulayabilecegi net, adim adim bir plana ve teknik talimata cevir."
    )
    plan, err = call_with_fallback(cfg, secrets, store, "commander", [{"role": "user", "content": plan_prompt}])
    if err or not plan:
        print(f"Mission durduruldu: {err}")
        return

    feedback = ""
    last_work = ""
    step = 2

    while step <= max_steps:
        # Isci: Uygulama
        print(f"\n\033[32m[Adim {step} - Isci: Uygulama]\033[0m")
        work_prompt = f"Asil Gorev: {goal}\n\nKomutan Plani:\n{plan}"
        if feedback:
            work_prompt += f"\n\nOnceki Ciktin:\n{last_work}\n\nKomutan Duzeltme Istegi:\n{feedback}"
        work, err = call_with_fallback(cfg, secrets, store, "worker", [{"role": "user", "content": work_prompt}])
        if err or not work:
            print(f"Mission durduruldu: {err}")
            return
        last_work = work
        step += 1

        if step > max_steps:
            break

        # Komutan: Denetim
        print(f"\n\033[36m[Adim {step} - Komutan: Denetim]\033[0m")
        review_prompt = (
            f"Asil Gorev: {goal}\n\nIscinin Urettigi Cikti:\n{last_work}\n\n"
            "Bu ciktiyi denetle. Eger eksiksiz ve dogruysa cevabina [ONAYLANDI] etiketiyle basla ve kisa ozet gec. "
            "Eksik veya hata varsa [REVIZE] etiketiyle baslayip sadece duzeltilmesi gerekenleri yaz."
        )
        review, err = call_with_fallback(cfg, secrets, store, "commander", [{"role": "user", "content": review_prompt}])
        if err or not review:
            print(f"Denetim hatasi: {err}")
            break
        step += 1

        if "[ONAYLANDI]" in review.upper() or "[APPROVED]" in review.upper():
            print("\n\033[33m=== MISSION TAMAMLANDI (Komutan Onayli) ===\033[0m")
            break
        feedback = review

    store.add_message(session_id, "user", f"/mission {goal}")
    store.add_message(session_id, "assistant", last_work)
    print("\033[90m(Son isci ciktisi oturuma kaydedildi; diske yazmak icin '/write <dosya>' kullanabilirsiniz.)\033[0m\n")


def run_chat_loop(resume_id: Optional[int] = None) -> None:
    cfg = load_config()
    secrets = load_secrets()
    store = MemoryStore()

    session_id = resume_id if resume_id is not None else store.create_session()
    ident = cfg.get("identity", {})
    bot_name = ident.get("name", "Orchestrator")
    title = f" {ident['user_title']}" if ident.get("user_title") else ""
    active_prof = cfg.get("active_profile", "default")
    current_role = "commander"

    print(f"\n=== {bot_name} (Oturum #{session_id} | Profil: {active_prof} | Rol: {current_role}) ===")
    print(f"Hos geldin{title}! Komutlar icin '/help', cikis icin '/exit' yaz.\n")

    while True:
        try:
            user_in = input(f"\033[36m({current_role})>\033[0m ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGorusuruz.")
            break

        if not user_in:
            continue
        if user_in.lower() in ("/exit", "/quit", "exit", "quit", "cik", "çık", "/cik", "/çık"):
            break
        if user_in == "/help":
            print(
                "  /mission <gorev>                   : Komutan->Isci->Denetim otomatik gorev modu\n"
                "  /role <commander|secretary|worker> : Aktif rolu degistir\n"
                "  /read <dosya>                      : Dosyayi baglama ekle (file_read)\n"
                "  /write <dosya>                     : Son AI cevabini diff+onay ile yaz (file_write)\n"
                "  /run <komut>                       : Onayli terminal komutu calistir (shell_exec)\n"
                "  /gh status | push <msg> | logs     : GitHub islemleri (github)\n"
                "  /budget                            : Bugunku tahmini harcamayi goster\n"
                "  /summarize                         : Oturumu Sekreter modelle ozetle\n"
                "  /exit                              : Cikis"
            )
            continue
        if user_in.startswith("/mission "):
            goal = user_in[9:].strip()
            if goal:
                run_mission(cfg, secrets, store, session_id, goal)
            continue
        if user_in.startswith("/role "):
            r = user_in.split(" ", 1)[1].strip()
            if r in ("commander", "secretary", "worker", "fallback"):
                current_role = r
                print(f"Aktif rol: {current_role}")
            continue
        if user_in == "/budget":
            print(f"Bugunku tahmini harcama: ${store.today_spend_usd():.5f} /${cfg['budget']['daily_limit_usd']:.2f}")
            continue
        if user_in.startswith("/read "):
            ok, content = read_file_safe(cfg, user_in[6:].strip())
            if ok:
                store.add_message(session_id, "user", f"[Dosya: {user_in[6:].strip()}]\n{content[:12000]}")
                print(f"Dosya baglama eklendi ({len(content)} karakter).")
            else:
                print(content)
            continue
        if user_in.startswith("/write "):
            msgs = store.get_messages(session_id, limit=5)
            last_ai = next((m["content"] for m in reversed(msgs) if m["role"] == "assistant"), "")
            if not last_ai:
                print("Yazilacak AI yaniti bulunamadi.")
                continue
            _, msg = write_file_with_diff(cfg, user_in[7:].strip(), last_ai)
            print(msg)
            continue
        if user_in.startswith("/run "):
            _, out = run_shell_safe(cfg, user_in[5:].strip())
            print(out)
            continue
        if user_in.startswith("/gh "):
            sub = user_in[4:].strip()
            if sub == "status":
                print(gh_status(cfg))
            elif sub.startswith("push "):
                print(gh_safe_push(cfg, sub[5:].strip()))
            elif sub == "logs":
                print(gh_failed_logs(cfg))
            else:
                print("Kullanim: /gh status | /gh push <mesaj> | /gh logs")
            continue
        if user_in == "/summarize":
            msgs = store.get_messages(session_id, limit=40)
            prompt = [{"role": "user", "content": "Asagidaki sohbeti maddeler halinde kisa ozetle:\n" + str(msgs)}]
            summary, err = call_with_fallback(cfg, secrets, store, "secretary", prompt, print_stream=False)
            if summary:
                store.replace_with_summary(session_id, summary)
                print("Oturum ozetlendi ve hafifletildi.")
            else:
                print(err)
            continue

        store.add_message(session_id, "user", user_in)
        history = store.get_messages(session_id, limit=24)
        reply, err = call_with_fallback(cfg, secrets, store, current_role, history, print_stream=True)
        if err:
            print(f"Hata: {err}")
        elif reply:
            store.add_message(session_id, "assistant", reply)
