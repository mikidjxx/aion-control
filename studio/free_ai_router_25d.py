"""Router nodi AI gratuiti AION: immagini, video, cervello. Zero spese.

Estende, non duplica:
- studio/free_gpu_ledger_25d.py: fonte di verita' su provider, quote e
  stato account (PROVIDERS/totals). Qui si aggiunge solo il routing per
  capacita' e il registro d'uso giornaliero.
- studio/wan_zerogpu_node_25d.py: il nodo Wan ZeroGPU ha gia' il suo
  QuotaGuard (1 key-shot/run); qui la sua quota entra nella catena video.
- studio/ai_router.py: routing specialistico verificato, resta separato.

Regole dure: niente nodi a pagamento, niente carta, niente multi-account,
niente scraping di servizi vietati (Vidnoz e simili restano fuori dalle
catene automatiche). Ogni nodo dichiara quota, costo in quota per uso e
stato onesto dal ledger: un nodo "da-attivare" non viene mai scelto finche'
Mirko non lo attiva; il router lo segnala e passa al fallback.

Il router NON chiama rete e NON lancia inferenza: decide il nodo, controlla
la quota locale e registra l'uso. L'esecuzione resta ai moduli nodo.
"""
from __future__ import annotations

import json
import os
import sys
import time

try:
    import free_gpu_ledger_25d as ledger
except Exception:  # pragma: no cover
    from studio import free_gpu_ledger_25d as ledger  # type: ignore
try:
    from audit_fix_guard_25d import autorizza_chiamata, filtra_candidati, LedgerQuote
except Exception:  # pragma: no cover
    from studio.audit_fix_guard_25d import (  # type: ignore
        autorizza_chiamata, filtra_candidati, LedgerQuote)

# Capacita' -> catena di fallback ordinata (primo = preferito).
# provider = chiave in ledger.PROVIDERS (o "interno" per la CPU della VM).
NODI = {
    # immagini professionali: keyframe benchmark (gate >= 60) o bozze
    "immagine-benchmark": [
        dict(id="hf-flux", provider="hf-zerogpu", modello="FLUX.2 klein 4B / Z-Image Turbo (Space ZeroGPU, Apache-2.0)",
             quota="5 min/giorno condivisi con Wan", costo_minuti=1.0,
             nota="keyframe finali via image_node_router_25d (quota guard secondi, licenze, dry-run): pochi, buoni, poi gate benchmark"),
        dict(id="z-image-turbo", provider=None, stato="attivo-verificato",
             modello="Z-Image-Turbo Tongyi-MAI Space ufficiale ZeroGPU (Apache-2.0)",
             quota="300s/giorno CONDIVISI LTX/Wan/Qwen; piano chinese_models_25d: residuo immagini 69s dopo hero+keyshot",
             costo_minuti=1.0,
             nota="host tongyi-mai-z-image-turbo.hf.space REGISTRATO e verificato 2027-01-02 (errore quota autenticato 60s richiesti vs 0s rimasti, nessun InvalidAccessToken); quota account esaurita quel giorno, hero LTX+Wan riservati 231s residuo 69s>=60s; gate+QA obbligatori"),
        dict(id="qwen-image-2512", provider=None, stato="attivo-verificato",
             modello="Qwen-Image-2512/Edit-2511 Space ufficiale ZeroGPU (Apache-2.0)",
             quota="fino a 120s prenotati/chiamata sulla stessa quota condivisa",
             costo_minuti=2.0,
             nota="host qwen-qwen-image.hf.space REGISTRATO e verificato 2027-01-02 (120s richiesti vs 0s rimasti); solo se residuo quota >=120s (giorno senza hero LTX); prompt enhancer OFF (DashScope); Qwen-Image 2.0 hosted escluso"),
        dict(id="clod-free", provider=None, stato="attivo-verificato",
             modello="CLoD clod/flux-1-schnell free verificato live 2027-01-01 (720x1280, costo $0, saldo $0)",
             quota="5 immagini free/giorno +5 premium lifetime; no carta; reset UTC; modelli free possono cambiare",
             costo_minuti=0.0,
             nota="chiave custom.clod; flux-2-dev e' a pagamento (402 senza saldo, nessun addebito): usare SOLO modelli free verificati; gate+Gemini QA obbligatori (primo keyframe QA 88/100); mai top-up/paid fallback; diritti commerciali da confermare in dashboard/terms prima pubblicazione"),
        dict(id="agnes-image-free", provider="agnes-free", modello="Agnes Image 2.1 Flash free/default 1K",
             quota="1K 20 RPM effettivi, 2K 10 RPM; quota giornaliera free non pubblicata",
             costo_minuti=0.0,
             nota="keyframe candidati batch3: gate+QA obbligatori, mai Token Plan; output senza rivendicazione Agnes, etichette IA intatte"),
        dict(id="lightning-flux-lora", provider="lightning-ai-starter", modello="FLUX.2 klein/Z-Image + LoRA identita su T4/L4 Lightning Jobs",
             quota="wallet 0,00 crediti verificato 2027-01-02: BLOCCATO zero-spese finche crediti free verificati; +25 con carta vietato", costo_minuti=2.0,
             nota="PRIORITA commerciale sopra Kaggle (termini Kaggle non commerciali); spend cap solo crediti free, auto-reload OFF, mai carta"),
        dict(id="kaggle-flux-lora", provider="kaggle", modello="FLUX.2 klein base 4B + LoRA identita AION (lora_identity_pack_25d)",
             quota="~30h/settimana T4", costo_minuti=2.0,
             nota="GUARD: termini Kaggle non commerciali, solo test interni, MAI keyframe per pubblicazione commerciale"),
        dict(id="ai-horde", provider=None, modello="AI Horde coda volontaria",
             quota="anonimo priorita minima, kudos se registrato",
             costo_minuti=0.0, stato="da-attivare",
             nota="background/varianti non urgenti, solo modelli licenza "
                  "pulita, condizione give-back, niente SLA"),
        dict(id="pollinations-bozza", provider="pollinations", modello="Pollinations classic",
             quota="1 req/45s con logo", costo_minuti=0.0,
             nota="SOLO bozze/layout, mai keyframe finali"),
    ],
    # video image-to-video dai keyframe promossi
    "video-i2v": [
        dict(id="ltx25-zerogpu", provider=None, stato="attivo-verificato",
             modello="LTX-2.5 distilled 22B Space ufficiale Lightricks (video+audio 24fps)",
             quota="300s/giorno condivisi; default 832x1472 2s prenota ~78s xlarge=~156s quota -> 1 hero shot/giorno",
             costo_minuti=2.6,
             nota="video_free_batch_25d.ltx_guard: mai auto_len, solo keyframe promossa, licenza commerciale ricavi <$10M; host lightricks-ltx-2-5.hf.space REGISTRATO e verificato 2027-01-02: hero shot da keyframe promossa tentato autenticato, ZeroGPU quota exceeded account (0s rimasti), riprovare dopo reset 24h; keyframe CLoD separati QA Gemini 85/100 pronta come input"),
        dict(id="wan-zerogpu", provider="hf-zerogpu", modello="Wan2.2 I2V A14B fp8 (wan_zerogpu_node_25d)",
             quota="5 min/giorno; 1 clip 3s ~75s di quota", costo_minuti=1.25,
             nota="key-shot: max 1 per run (QuotaGuard del nodo)"),
        dict(id="wan-animate-2-selfhost", provider=None, stato="manuale",
             modello="Wan-Animate-2 Apache-2.0 self-host (driving video -> personaggio)",
             quota="0 hosted free; riferimento 8xA800 720p / 2xA800 480p", costo_minuti=0.0,
             nota="chinese_models_25d.guard: solo GPU propria/futura; Kling/Vidu/PixVerse/Hailuo free non commerciali esclusi, MiniMax/Hunyuan UE esclusi"),
        dict(id="skyreels-v3-selfhost", provider=None, stato="manuale",
             modello="SkyReels V3 R2V/estensione/avatar self-host (Skywork Community License)",
             quota="0 hosted free; R2V 14B 720p/24fps", costo_minuti=0.0,
             nota="commerciale con attribuzione+copia licenza; mai servizio internet senza review/registrazione"),
        dict(id="clod-video-free", provider=None, stato="da-attivare",
             modello="CLoD free: 3 video/giorno stessa chiave (modello free non ancora verificato)",
             quota="no carta; reset UTC; modello free non specificato pubblicamente",
             costo_minuti=0.0,
             nota="chiave collegata e saldo $0 verificati 2027-01-01, ma nessun modello video free provato: resta da-attivare finche' un job free non completa a costo $0; segmenti da keyframe promossi; QA per segmento; mai top-up"),
        dict(id="agnes-video-free", provider="agnes-free", modello="Agnes Video 2.5 Flash / v2.0 free/default async",
             quota="1 RPM effettivo; quota giornaliera free non pubblicata; tetto AION 24 segmenti/giorno",
             costo_minuti=0.0,
             nota="segmenti candidati da keyframe promossi, QA per segmento; 500s/giorno e' Token Plan pagato, mai contato"),
        dict(id="lightning-wan", provider="lightning-ai-starter", modello="Wan2.2/LTX su T4/L4 Lightning Jobs/Studio SSH",
             quota="wallet 0,00 crediti verificato 2027-01-02: BLOCCATO zero-spese finche crediti free verificati", costo_minuti=6.0,
             nota="PRIORITA commerciale sopra Kaggle; batch segmenti pubblicabili, spend cap crediti free, mai carta/top-up"),
        dict(id="kaggle-wan", provider="kaggle", modello="Wan2.2 / LTX su T4",
             quota="~30h/settimana, sessioni max 12h", costo_minuti=6.0,
             nota="GUARD: termini Kaggle non commerciali, solo prove interne, MAI segmenti pubblicabili"),
        dict(id="kaggle-sorella-wan", provider="kaggle-sorella", modello="Wan2.2 / LTX su T4",
             quota="~30h/settimana (account sorella)", costo_minuti=6.0,
             nota="GUARD Kaggle non commerciale: solo test interni, ledger separato"),
        dict(id="kaggle-fratello-wan", provider="kaggle-fratello", modello="Wan2.2 / LTX su T4",
             quota="~30h/settimana (account fratello)", costo_minuti=6.0,
             nota="GUARD Kaggle non commerciale: solo test interni, ledger separato"),
    ],
    # cervello: storyboard, caption, QA testuale, metadata
    "cervello": [
        dict(id="cf-workers-ai", provider="interno",
             modello="Cloudflare Workers AI binding env.AI (gia' nel Worker)",
             quota="10.000 Neurons/giorno gratis, reset 00:00 UTC; "
                   "tetto AION 9.000 stimati/giorno",
             costo_minuti=0.0,
             nota="nessun nuovo account/chiave; ATTENZIONE piano Workers "
                  "paid: oltre 10.000 Neurons si paga, quindi guard "
                  "rigido e max_tokens basso, mai modelli paid-only"),
        dict(id="groq", provider="groq-free", modello="LLM open via Groq free",
             quota="rate-limited free, niente carta", costo_minuti=0.0,
             nota="storyboard/caption/QA; zero ore GPU video"),
        dict(id="openrouter-free", provider=None, modello="modelli :free OpenRouter (max_price=0)",
             quota="free rate-limited", costo_minuti=0.0, stato="attivo-verificato",
             nota="riserva cervello verificata live (ledger openrouter-free, test :free costo $0): solo modelli :free max_price=0, mai fallback a pagamento"),
        dict(id="gemini-free", provider=None,
             modello="gemini-3.5-flash-lite via Google AI Studio (chiave Mirko)",
             quota="free senza carta, limiti per progetto da verificare "
                   "in AI Studio; tetto AION 400 req/giorno",
             costo_minuti=0.0, stato="attivo-verificato",
             nota="cervello multimodale verificato live 2027-01-01 (models+chat+QA immagine HTTP 200); storyboard/QA keyframe/metadata; NON collegare billing; "
                  "free tier: Google puo' usare prompt/risposte per "
                  "migliorare prodotti, niente dati sensibili"),
        dict(id="gemini-sorella-free", provider=None,
             modello="gemini-3.5-flash-lite via Google AI Studio (chiave sorella)",
             quota="free senza carta, limiti per progetto; tetto AION separato 400 req/giorno",
             costo_minuti=0.0, stato="attivo-verificato",
             nota="account sorella con consenso, ledger separato; verificato live 2027-01-01 models+chat HTTP 200; dopo Mirko in routing; mai billing/dati sensibili"),
        dict(id="gemini-fratello-free", provider=None,
             modello="gemini-3.5-flash-lite via Google AI Studio (chiave fratello)",
             quota="free senza carta, limiti per progetto; tetto AION separato 400 req/giorno",
             costo_minuti=0.0, stato="attivo-verificato",
             nota="account fratello con consenso, ledger separato; verificato live 2027-01-01 models+chat HTTP 200; dopo Mirko e sorella in routing; mai billing/dati sensibili"),
        dict(id="clod-cervello", provider=None, stato="attivo-verificato",
             modello="CLoD clod/gemma-4-31b-it free verificato live 2027-01-01 (chat HTTP 200, costo $0)",
             quota="50 req + 200k token/giorno free; reset UTC; no carta",
             costo_minuti=0.0,
             nota="riserva cervello dopo pool Gemini; free models mai addebitati, 429 a quota finita; mai top-up/modelli paid; niente dati sensibili"),
        dict(id="vaaya-free", provider=None, stato="attivo-verificato",
             modello="Vaaya vaaya/free verificato live 2027-01-01 (chat HTTP 200, 35 token)",
             quota="200k token/giorno free, 199.976 residui alla verifica; no carta; reset mezzanotte IST; 30 RPM",
             costo_minuti=0.0,
             nota="check GitHub fatto da Mirko; riserva cervello dopo CLoD; mai modelli paid/saldo/credito; one account/person; niente dati sensibili"),
        dict(id="ovh-anonimo-ue", provider=None,
             modello="OVHcloud AI Endpoints anonimo UE (OpenAI-compatibile)",
             quota="2 req/min per IP/modello, nessun account/chiave/carta",
             costo_minuti=0.0, stato="da-verificare",
             nota="fallback UE basso-rate metadata/QA; chiavi autenticate "
                  "richiedono pagamento: mai; allowlist modelli"),
        dict(id="agnes-text-free", provider="agnes-free", modello="Agnes Flash free/default",
             quota="20 RPM effettivi, quota giornaliera non pubblicata", costo_minuti=0.0,
             nota="riserva storyboard/metadata batch3; account personale Mirko, mai Token Plan"),
        dict(id="bytez-free", provider="bytez-free", modello="Bytez open <=7B serverless GPU",
             quota="$1 crediti/4 settimane, 1 concorrente, billing None", costo_minuti=0.0,
             nota="riserva piccola ricorrente batch3; auto-reload OFF, mai carta"),
        dict(id="interno-cpu", provider="interno", modello="regole/template interni motore",
             quota="illimitata VM", costo_minuti=0.0,
             nota="fallback sempre disponibile, qualita' base"),
    ],
    # QA multimodale: giudizio su keyframe/contact sheet veri
    "qa-multimodale": [
        dict(id="gemini-free", provider=None,
             modello="gemini-3.5-flash-lite multimodale (AI Studio)",
             quota="free senza carta; tetto AION 400 req/giorno",
             costo_minuti=0.0, stato="attivo-verificato",
             nota="QA immagini/keyframe/storyboard; mai billing, "
                  "niente dati sensibili nel free tier"),
        dict(id="gemini-sorella-free", provider=None,
             modello="gemini-3.5-flash-lite multimodale (AI Studio sorella)",
             quota="free senza carta; tetto AION separato 400 req/giorno",
             costo_minuti=0.0, stato="attivo-verificato",
             nota="riserva QA dopo Mirko; consenso e ledger separati; mai billing"),
        dict(id="gemini-fratello-free", provider=None,
             modello="gemini-3.5-flash-lite multimodale (AI Studio fratello)",
             quota="free senza carta; tetto AION separato 400 req/giorno",
             costo_minuti=0.0, stato="attivo-verificato",
             nota="riserva QA dopo Mirko e sorella; consenso e ledger separati; mai billing"),
        dict(id="bytez-vision-free", provider="bytez-free", modello="Bytez vision open <=7B (se in catalogo free)",
             quota="$1 crediti/4 settimane ~3,86h inferenza 7B", costo_minuti=0.0,
             nota="QA riserva batch3 solo se modello vision <=7B disponibile e termini confermati"),
        dict(id="interno-cpu", provider="interno",
             modello="benchmark gate + metriche interne",
             quota="illimitata VM", costo_minuti=0.0,
             nota="fallback deterministico sempre disponibile"),
    ],
    "audio-tts": [
        dict(id="kokoro-piper", provider="kokoro-piper-cpu", modello="Kokoro EN default af_heart + Piper EN; IT solo esplicito",
             quota="illimitata VM", costo_minuti=0.0, nota="gia' nel motore"),
        dict(id="vaaya-tts-en", provider=None, stato="attivo-verificato",
             modello="Vaaya Kokoro EN af_heart + Whisper large-v3-turbo verificati live 2027-01-01 (HTTP 200)",
             quota="TTS 5.000 caratteri/giorno (4.947 residui alla verifica), Whisper 30 min/giorno (1.797s residui); no carta",
             costo_minuti=0.0, nota="voci inglesi riserva dopo Kokoro/Piper interno; mai credito/saldo"),
        dict(id="groq-tts", provider="groq-free", modello="TTS EN/Whisper Groq free",
             quota="rate-limited free", costo_minuti=0.0, nota="riserva inglese"),
    ],
    # app satellite pubbliche fan: SOLO manuale Mirko (base44_manual_25d)
    "app-satellite": [
        dict(id="cloudflare-satellite", provider="interno",
             modello="Cloudflare Workers/Pages satellite (Glitch morto 2025)",
             quota="Workers 100k req/giorno, Pages statico illimitato",
             costo_minuti=0.0,
             nota="primario app satellite; Glitch hosting chiuso "
                  "2025-07-08, Replit/ValTown/Deno evitati"),
        dict(id="base44-satellite", provider=None, stato="manuale",
             modello="Base44 free app builder (Wix)",
             quota="25 msg/mese, 5 app pubbliche, niente export codice",
             costo_minuti=0.0,
             nota="votazioni/idee fan pubbliche; mai nucleo o dati privati"),
        dict(id="interno-cpu", provider="interno", modello="pagine AION su Cloudflare",
             quota="illimitata", costo_minuti=0.0,
             nota="fallback: tutto cio' che conta resta sul nostro sito"),
    ],
    "agente-manuale": [
        dict(id="perplexity-computer", provider=None, stato="manuale",
             modello="Perplexity Computer Light $25 crediti free account",
             quota="claim entro 31 gen 2027; GitHub >=90 giorni; no carta; scadenza crediti non pubblicata",
             costo_minuti=0.0,
             nota="agente manuale ricerca/codice, NON API; auto-recharge off, mai carta; output verificato prima uso"),
        dict(id="interno-cpu", provider="interno", modello="agenti AION interni",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "agente-workflow": [
        dict(id="langgraph-interno", provider="interno", modello="LangGraph MIT orchestrazione interna",
             quota="illimitata VM/PC", costo_minuti=0.0,
             nota="preferito: MIT, checkpoint/interrupt gia' meccanismo AION; solo API ufficiali"),
        dict(id="google-adk-interno", provider="interno", modello="Google ADK Apache-2.0",
             quota="framework gratis, modello separato (Gemini free)", costo_minuti=0.0,
             nota="riserva orchestrazione; mai Flow/Vids automatizzati"),
        dict(id="dify-n8n-interno", provider="interno", stato="manuale",
             modello="Dify Community (Apache modificata) / n8n (Sustainable Use)",
             quota="self-host interno gratis", costo_minuti=0.0,
             nota="SOLO interno: mai hosted/rivendita a terzi (agente_guard); installare solo se serve canvas visuale"),
        dict(id="xpectrum-free-credit", provider=None, stato="da-attivare",
             modello="Xpectrum multi-agent API cloud.xpectrum.dev/v1",
             quota="$10 signup no carta; poi $0.001/run + modelli/terzi at cost; scadenza non pubblicata",
             costo_minuti=0.0,
             nota="mai auto finche chiave custom.xpectrum e saldo non verificati; stop prima esaurimento; mai carta/top-up/voce a pagamento; diritti output da confermare"),
        dict(id="interno-cpu", provider="interno", modello="agenti AION interni",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "dev-vm": [
        dict(id="tesser-free-credit", provider=None, stato="attivo-verificato",
             modello="Tesser dev VM CPU small/standard (coordina ambienti sviluppo)",
             quota="$5 una tantum no carta; 3 VM awake; small 111h o standard 62.5h teoriche; asleep gratis",
             costo_minuti=0.0,
             nota="ATTIVO-VERIFICATO 2027-01-02 custom.tesser org Mirko: usage HTTP200 piano Free grant 500c spent 0c overage false; box small test AION_TESSER_OK 1CPU 3805MB poi rimossa, awake 2s spent 0c; CPU only non GPU; beta no SLA box US; spend cap credito free, mai upgrade/carta; export prima rimozione; token solo vault"),
        dict(id="interno-cpu", provider="interno", modello="VM AION + GitHub Actions CI progetto",
             quota="illimitata VM / CI repo pubblico", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "media-manuale": [
        dict(id="next-u-trial", provider=None, stato="manuale",
             modello="Next U MCP immagine/video/musica guidata",
             quota="120 crediti/7 giorni segnalati Uneed, primi100/no-carta non confermati ufficialmente",
             costo_minuti=0.0,
             nota="solo test manuale; diritti commerciali non verificati su terms ufficiali: niente pubblicazione monetizzata; mai comprare crediti"),
        dict(id="videoo-quarantena", provider=None, stato="manuale",
             modello="Videoo editor agentico desktop",
             quota="500 crediti/mese free segnalati",
             costo_minuti=0.0,
             nota="quarantena: conflitto watermark/commerciale free vs paid; solo test dopo chiarimento"),
        dict(id="google-flow-manuale", provider=None, stato="manuale",
             modello="Google Flow Veo 3.1 Lite 8s 720p (50 crediti/giorno=5 clip)",
             quota="refresh prima generazione, no rollover; picco 15-18 Roma free bloccabile",
             costo_minuti=0.0,
             nota="MANUALE Mirko, nessuna API: mai scraping; pacchetto video_free_batch_25d.pacchetto_flow; SynthID invisibile, watermark visibile/diritti da verificare"),
        dict(id="google-vids-manuale", provider=None, stato="manuale",
             modello="Google Vids Omni 2.1 Flash 3-15s 720/1080p, 25 clip entro 2027-01-31",
             quota="pool 25 prudente totale, poi 4/mese; EEA niente upload edit AI",
             costo_minuti=0.0,
             nota="MANUALE Mirko, nessuna API; pacchetto_vids; watermark/diritti commerciali da verificare prima pubblicazione"),
        dict(id="ovi-locale", provider=None, stato="manuale",
             modello="Ovi 1.1 Apache-2.0 video+audio 10s 960x960",
             quota="GPU propria 32GB (24GB fp8); VM senza GPU non eseguibile",
             costo_minuti=0.0,
             nota="solo se arriva GPU >=24GB; niente download pesi ora"),
        dict(id="interno-cpu", provider="interno", modello="pipeline AION interna",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "quantum-optimizer": [
        dict(id="scheduler-h24-esatto", provider="interno", modello="QUBO branch&bound esatto H24 (quantum_potential_25d)",
             quota="illimitata VM n<=28; OR-Tools CP-SAT Apache-2.0 opzionale PC/Tesser", costo_minuti=0.0,
             nota="quote/conflitti H24: base 990 vs greedy 985, stress 875 vs 800; QPU mai render"),
        dict(id="classico-annealing", provider="interno", modello="QUBO simulated annealing interno (quantum_25d)",
             quota="illimitata VM", costo_minuti=0.0,
             nota="baseline obbligatoria: QPU mai render/video, solo ottimizzazione combinatoria"),
        dict(id="open-quantum-public", provider=None, stato="da-attivare",
             modello="Open Quantum Public QPU IonQ/Rigetti/IQM/AQT",
             quota="$50 Spark/90 giorni no carta, scadenza 90d claim", costo_minuti=0.0,
             nota="SOLO circuiti non sensibili pubblici; costo stimato e conferma; mai top-up/carta; attribuzione"),
        dict(id="eurohpc-quantum", provider=None, stato="manuale",
             modello="EuroHPC Quantum Access Pilot UE",
             quota="gratis se approvato, cut-off mensili, 3/6 mesi", costo_minuti=0.0,
             nota="candidatura industria Italia; pacchetto quantum_25d; non self-service"),
        dict(id="cineca-sol-hpc", provider=None, stato="manuale",
             modello="CINECA SOL Pasqal Bologna via Leonardo / TGCC RUBY free open research",
             quota="CINECA chi/costo coming soon; TGCC free R&D UE eDARI/EuroHPC", costo_minuti=0.0,
             nota="pacchetto quantum_potential_25d; candidatura manuale; QPU mai render"),
        dict(id="iqm-starter-quarantena", provider=None, stato="manuale",
             modello="IQM Resonance Starter", quota="fino a 30 crediti/mese, no carta", costo_minuti=0.0,
             nota="quarantena: licenza ricerca/test/valutazione/feedback, guard blocca commerciale"),
        dict(id="qollab-quarantena", provider=None, stato="manuale",
             modello="Qollab IonQ Forte", quota="100 crediti/30 giorni dichiarati, contraddetti da Grant Program", costo_minuti=0.0,
             nota="quarantena: richiede saldo reale verificato + accettazione MIT; mai automatico; Alice&Bob escluso carta/offline"),
    ],
    "quantum-simulator": [
        dict(id="qbraid-sim-free", provider=None, stato="attivo-verificato",
             modello="qBraid QIR Simulator Free verificato live",
             quota="100 job/giorno/simulatore, 25 circuiti GPU-sim, 100 CPU-h/mese, 15GB", costo_minuti=0.0,
             nota="verificato e riverificato 2027-01-02: piano Free, crediti 0, autoSwitchToCredits OFF, QIR 99/100 rimasti alla riverifica, Bell 100 shot costo 0; QPU/paid bloccati"),
        dict(id="quanter-free-quarantena", provider=None, stato="manuale",
             modello="Quanter Free simulatore 26 qubit API QAOA/QSVM/VQE",
             quota="no carta 300 esperimenti/mese 40 CPU-h/mese", costo_minuti=0.0,
             nota="quarantena: termini commerciali non trovati, solo sintetico manuale mai automatico; QPU non ancora"),
        dict(id="qaoa-statevector-locale", provider="interno", modello="QAOA p=1 statevector numpy RAM guard n<=16",
             quota="illimitata VM", costo_minuti=0.0,
             nota="benchmark prob ottimo 2,11% vs uniforme 0,39%; classico esatto vince"),
        dict(id="pasqal-emu-free", provider=None, stato="da-attivare",
             modello="Pasqal Explorer EMU_FREE analogico CPU",
             quota="free, max 10 concorrenti, bassa priorita'", costo_minuti=0.0,
             nota="solo emulatore; FRESNEL contratto fuori; login/service account + project ID"),
        dict(id="classico-annealing", provider="interno", modello="simulatore/classico interno",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "upscale-interp": [
        dict(id="lightning-rife-esrgan", provider="lightning-ai-starter", modello="RIFE + Real-ESRGAN su T4/L4 Lightning",
             quota="wallet 0,00 crediti verificato 2027-01-02: BLOCCATO zero-spese finche crediti free verificati", costo_minuti=3.0,
             nota="finish commerciale sopra Kaggle; mai carta/auto-reload"),
        dict(id="kaggle-rife-esrgan", provider="kaggle", modello="RIFE + Real-ESRGAN T4",
             quota="~30h/settimana", costo_minuti=3.0,
             nota="GUARD Kaggle non commerciale: solo test interni"),
        dict(id="hf-rife-esrgan", provider="hf-zerogpu", modello="RIFE / Real-ESRGAN ZeroGPU",
             quota="5 min/giorno condivisi", costo_minuti=0.5,
             nota="solo ritocchi brevi: la quota serve a Wan/FLUX"),
        dict(id="amd-mi300x", provider="amd-developer-cloud", modello="AMD MI300X ROCm batch render/upscale",
             quota="$100 crediti su domanda ~50h, scadenza 30 giorni", costo_minuti=0.0,
             nota="batch3 una tantum: attivare solo a workload ROCm pronto, distruggere istanza a fine job, mai carta"),
        dict(id="interno-cpu", provider="interno", modello="ffmpeg minterpolate/scale CPU",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback lento ma gratis"),
    ],
    # programmi gratuiti locali (free_programs_25d): zero quota cloud
    "programmi-locali": [
        dict(id="programmi-interni", provider="interno",
             modello="darktable-cli grade + Tiled layout + Shotcut/MLT melt (free_programs_25d)",
             quota="illimitata VM/PC, licenze GPL/BSD", costo_minuti=0.0,
             nota="preferire sempre ai servizi cloud per grade/layout/montaggio: zero quota, output commerciale pulito"),
    ],
    # ambienti sviluppo locali (docs/ambienti-sviluppo.md)
    "devenv-locale": [
        dict(id="devenv-interno", provider="interno",
             modello="JupyterLite/Pyodide browser + devcontainer/Nix/Podman + Godot 4.8/Blender 4.2.9",
             quota="illimitata VM/PC", costo_minuti=0.0,
             nota="default sviluppo: Tesser CPU remota solo su richiesta cpu=remota, per non bruciare il credito $5; WebContainers quarantena licenza"),
    ],
    # AI locale CPU leggera (ram_optimizer_25d): zero quota, RAM cappata
    "ai-locale": [
        dict(id="onnxruntime-cpu", provider="interno",
             modello="ONNX Runtime 1.32 MIT CPUExecutionProvider (installato e benchmarkato VM 2027-01-02)",
             quota="illimitata VM/PC, RSS ~250MiB", costo_minuti=0.0,
             nota="inferenza ONNX senza torch: upscale/QA/segmentazione; tile conv 256x256 3.1ms/frame 2 thread"),
        dict(id="sherpa-onnx", provider=None, stato="da-attivare",
             modello="sherpa-onnx Apache-2.0 TTS/ASR offline su ORT",
             quota="illimitata locale", costo_minuti=0.0,
             nota="voci inglesi riserva offline; modelli licenza commerciale verificata"),
        dict(id="llama-cpp-locale", provider=None, stato="da-attivare",
             modello="llama.cpp MIT GGUF <=3B Q4 storyboard/metadata offline",
             quota="illimitata locale, RSS ~2.5GiB", costo_minuti=0.0,
             nota="mai insieme a render pesante: ram_optimizer plan_parallelism obbligatorio"),
        dict(id="openvino-cpu", provider=None, stato="da-attivare",
             modello="OpenVINO Apache-2.0 INT8/INT4 Intel CPU/iGPU/NPU",
             quota="illimitata locale", costo_minuti=0.0,
             nota="solo se ORT non basta (PC Mirko Intel); wheel pesante"),
        dict(id="ncnn-vulkan", provider=None, stato="manuale",
             modello="ncnn BSD-3 Vulkan RIFE/Real-ESRGAN leggeri",
             quota="illimitata su GPU integrata PC", costo_minuti=0.0,
             nota="serve Vulkan reale: non in VM"),
    ],
    # GPU render trial/manuali (ram_optimizer_25d NEW_NODES)
    "gpu-render": [
        dict(id="render-network-blender", provider=None, stato="manuale",
             modello="Render Network Blender Cycles GPU decentralizzate, crediti gratis nuovi utenti Blender riportati 50-100 EUR",
             quota="crediti una tantum da verificare saldo dopo signup", costo_minuti=0.0,
             nota="MAI comprare crediti/carta; scene cifrate non riscaricabili: backup locale; verificare saldo reale prima di contarlo"),
        dict(id="molab-notebook", provider=None, stato="manuale",
             modello="molab notebook free GPU/RAM ampia esperimenti Wan/LTX",
             quota="non garantita", costo_minuti=0.0,
             nota="quota/commerciale non garantiti: solo test finche' non verificato"),
        dict(id="paperspace-gradient-free", provider=None, stato="manuale",
             modello="Paperspace Gradient free GPU M4000 progetti pubblici",
             quota="free tier progetti pubblici", costo_minuti=0.0,
             nota="progetti pubblici: niente asset privati; commerciale da verificare"),
        dict(id="akash-trial", provider=None, stato="manuale",
             modello="Akash trial $1/30gg no carta",
             quota="trial CPU-only secondo onboarding ufficiale", costo_minuti=0.0,
             nota="QUARANTENA: GPU richiede crediti oltre trial/carta, NON conta come GPU gratis"),
    ],
}

# Stati ledger che rendono un nodo utilizzabile in automatico.
STATI_ATTIVI = {"attivo", "attivo-verificato", "attivo-bozze",
                "token-verificato"}

# --- Batch 3 ottimizzazione router/quota/guard (post PR #440) ----------
# Audit main 59ae426: il guard commerciale copriva SOLO Kaggle; nodi con
# diritti output da confermare (CLoD/Agnes/Lightning/Bytez/Vaaya-TTS) e le
# bozze con logo passavano nel default commerciale. Le quote in unita'
# (immagini/req/token/caratteri) erano solo testo: costo_minuti=0 = nessun
# tetto locale. Groq/OpenRouter attivi ma mai scelti (stato stale).
# Classificazione commerciale esplicita per nodo (default: "ok" solo per
# interno/licenze aperte verificate; il resto va dichiarato qui).
COMMERCIALE_VIETATO = {  # mai output pubblicabile, nemmeno con conferma
    "pollinations-bozza", "next-u-trial", "videoo-quarantena",
    "iqm-starter-quarantena", "akash-trial",
    "molab-notebook", "paperspace-gradient-free"}
COMMERCIALE_DA_CONFERMARE = {  # solo con diritti_confermati=True esplicito
    "clod-free", "clod-video-free", "agnes-image-free", "agnes-video-free",
    "agnes-text-free", "lightning-flux-lora", "lightning-wan",
    "lightning-rife-esrgan", "bytez-free", "bytez-vision-free",
    "vaaya-tts-en", "groq-tts", "xpectrum-free-credit",
    "open-quantum-public", "perplexity-computer", "base44-satellite",
    "google-flow-manuale", "google-vids-manuale", "qollab-quarantena",
    "render-network-blender"}
# Provider evitati per scelta Mirko / carta obbligatoria: mai instradati,
# nemmeno in test-interno, anche se un domani entrassero in una catena.
PROVIDER_VIETATI = ("oracle", "anyscale", "modal", "ovhcloud-trial",
                    "vidnoz", "runpod", "vast", "salad")
# Quote in unita': id -> (unita, costo default per uso, tetto AION/giorno,
# fuso reset). Tetti sotto la quota reale = riserva per retry/manuale.
# Stesso id in piu' capacita' (Gemini cervello+QA) = pool condiviso.
QUOTE_UNITA = {
    "clod-free": ("immagini", 1, 4, "UTC"),          # 5/giorno, riserva 1
    "clod-video-free": ("video", 1, 2, "UTC"),       # 3/giorno, riserva 1
    "clod-cervello": ("richieste", 1, 45, "UTC"),    # 50 req/200k tok
    "vaaya-free": ("token", 2000, 180_000, "Asia/Kolkata"),  # 200k, IST
    "vaaya-tts-en": ("caratteri", 500, 4_500, "Asia/Kolkata"),  # 5k char
    "gemini-free": ("richieste", 1, 350, "UTC"),
    "gemini-sorella-free": ("richieste", 1, 350, "UTC"),
    "gemini-fratello-free": ("richieste", 1, 350, "UTC"),
    "groq": ("richieste", 1, 90, "UTC"),
    "groq-tts": ("richieste", 1, 90, "UTC"),
    "openrouter-free": ("richieste", 1, 40, "UTC"),
    "tesser-free-credit": ("minuti-awake", 30, 600, "Europe/Rome"),
    "qbraid-sim-free": ("job", 1, 90, "UTC"),        # 100 job/giorno/sim
    "agnes-image-free": ("richieste", 1, 100, "UTC"),
    "agnes-video-free": ("segmenti", 1, 20, "UTC"),  # tetto AION 24
}
LINGUE_NODO = {  # audio-tts: inglese default, italiano solo esplicito
    "kokoro-piper": ["en", "it"], "vaaya-tts-en": ["en"],
    "groq-tts": ["en"]}


def commerciale_nodo(nodo: dict) -> str:
    # Audit: fail-closed anche qui, il guard unico decide in instrada().
    if str(nodo.get("provider") or "").startswith("kaggle"):
        return "vietato"
    if nodo["id"] in COMMERCIALE_VIETATO:
        return "vietato"
    if nodo["id"] in COMMERCIALE_DA_CONFERMARE:
        return "da-confermare"
    return "ok"


def provider_vietato(nodo: dict) -> bool:
    testo = f"{nodo['id']} {nodo.get('provider') or ''}".lower()
    return any(v in testo for v in PROVIDER_VIETATI)


for _nodi in NODI.values():
    for _n in _nodi:
        _n["commerciale"] = commerciale_nodo(_n)
        if _n["id"] in QUOTE_UNITA:
            _u, _c, _t, _tz = QUOTE_UNITA[_n["id"]]
            _n.update(unita=_u, costo_unita=_c, tetto_unita_giorno=_t,
                      reset_tz=_tz)
        if _n["id"] in LINGUE_NODO:
            _n["lingue"] = LINGUE_NODO[_n["id"]]


def stato_nodo(nodo: dict) -> str:
    if nodo["provider"] == "interno":
        return "attivo"
    if nodo["provider"] is None:
        return nodo.get("stato", "da-verificare")
    return ledger.PROVIDERS.get(nodo["provider"], {}).get(
        "status", "sconosciuto")


def nodo_attivo(nodo: dict) -> bool:
    return stato_nodo(nodo) in STATI_ATTIVI


class RegistroQuote:
    """Registro locale d'uso giornaliero: minuti quota + unita' per nodo.

    Batch 3: tetti in unita' reali (immagini CLoD, richieste Gemini/Groq,
    token/caratteri Vaaya, minuti-awake Tesser, job qBraid) con data di
    reset nel fuso del provider (UTC, IST per Vaaya), pool condiviso per
    id riusato tra capacita' (Gemini cervello+QA) e scrittura atomica.
    Compatibile col vecchio formato {data: {nodo: minuti}}.
    """

    def __init__(self, percorso: str | None = None,
                 tetti_minuti_giorno: dict | None = None,
                 tetti_unita_giorno: dict | None = None):
        self.percorso = percorso or os.path.expanduser(
            "~/workspace/aion-free-ai-quota.json")
        self.tetti = tetti_minuti_giorno or {
            "hf-flux": 2.0, "wan-zerogpu": 2.5, "hf-rife-esrgan": 0.5,
            # host HF registrati 2027-01-02, quota ZeroGPU condivisa 300s:
            # LTX hero 156s + Wan 75s riservati, residuo immagini 69s
            "ltx25-zerogpu": 2.6, "z-image-turbo": 1.0,
            "qwen-image-2512": 2.0,
        }
        self.tetti_unita = tetti_unita_giorno or {
            k: v[2] for k, v in QUOTE_UNITA.items()}

    def _oggi(self, tz: str = "Europe/Rome") -> str:
        try:
            from datetime import datetime
            from zoneinfo import ZoneInfo
            return datetime.now(ZoneInfo(tz)).strftime("%Y-%m-%d")
        except Exception:
            return time.strftime("%Y-%m-%d")

    def _leggi(self) -> dict:
        try:
            with open(self.percorso) as f:
                return json.load(f)
        except Exception:
            return {}

    def _scrivi(self, dati: dict) -> None:
        os.makedirs(os.path.dirname(self.percorso) or ".", exist_ok=True)
        tmp = self.percorso + ".tmp"
        with open(tmp, "w") as f:
            json.dump(dati, f, indent=1)
        os.replace(tmp, self.percorso)  # atomico: niente file troncati

    def usato_oggi(self, nodo_id: str) -> float:
        return float(self._leggi().get(self._oggi(), {}).get(nodo_id, 0.0))

    def residuo(self, nodo: dict) -> float | None:
        tetto = self.tetti.get(nodo["id"])
        if tetto is None:
            return None
        return round(tetto - self.usato_oggi(nodo["id"]), 2)

    def _chiave_unita(self, nodo: dict) -> str:
        return f"{self._oggi(nodo.get('reset_tz', 'Europe/Rome'))}|{nodo['id']}"

    def usato_unita_oggi(self, nodo: dict) -> float:
        return float(self._leggi().get("unita", {}).get(
            self._chiave_unita(nodo), 0.0))

    def residuo_unita(self, nodo: dict) -> float | None:
        tetto = self.tetti_unita.get(nodo["id"])
        if tetto is None:
            return None
        return round(tetto - self.usato_unita_oggi(nodo), 2)

    def puo_usare(self, nodo: dict, quantita: float | None = None
                  ) -> tuple[bool, str]:
        if provider_vietato(nodo):
            return False, (f"provider vietato zero-carta/scelta Mirko: "
                           f"{nodo['id']} (Oracle/Anyscale/carta evitati)")
        if not nodo_attivo(nodo):
            return False, (f"nodo {nodo['id']} non attivo "
                           f"(stato ledger: {stato_nodo(nodo)})")
        residuo = self.residuo(nodo)
        if residuo is not None and residuo < nodo["costo_minuti"]:
            return False, (f"quota giornaliera {nodo['id']} esaurita: "
                           f"residuo {residuo} min, costo "
                           f"{nodo['costo_minuti']} min")
        residuo_u = self.residuo_unita(nodo)
        costo_u = (nodo.get("costo_unita", 1) if quantita is None
                   else quantita)
        if residuo_u is not None and residuo_u < costo_u:
            return False, (f"quota unita' {nodo['id']} esaurita: residuo "
                           f"{residuo_u} {nodo.get('unita', 'unita')}, "
                           f"costo {costo_u} (reset {nodo.get('reset_tz')})")
        return True, "ok"

    def registra(self, nodo: dict, quantita: float | None = None) -> dict:
        dati = self._leggi()
        giorno = dati.setdefault(self._oggi(), {})
        giorno[nodo["id"]] = round(
            float(giorno.get(nodo["id"], 0.0)) + nodo["costo_minuti"], 2)
        costo_u = (nodo.get("costo_unita", 1) if quantita is None
                   else quantita)
        if nodo["id"] in self.tetti_unita:
            unita = dati.setdefault("unita", {})
            chiave = self._chiave_unita(nodo)
            unita[chiave] = round(float(unita.get(chiave, 0.0)) + costo_u, 2)
        self._scrivi(dati)
        return dict(nodo=nodo["id"], residuo_minuti=self.residuo(nodo),
                    residuo_unita=self.residuo_unita(nodo),
                    unita=nodo.get("unita"))


def _catena(capacita: str, qualita: str, cpu: str) -> list:
    """Ordine ottimizzato: risparmio preserva Gemini per la QA multimodale
    e il credito Tesser; massima mette Gemini Mirko per primo."""
    nodi = list(NODI[capacita])
    if capacita == "cervello" and qualita == "risparmio":
        dopo = [n for n in nodi if n["id"].startswith("gemini-")]
        prima = [n for n in nodi if not n["id"].startswith("gemini-")]
        # Gemini famiglia dopo le riserve testuali, prima dei da-attivare
        idx = next((i for i, n in enumerate(prima)
                    if not nodo_attivo(n)), len(prima))
        nodi = prima[:idx] + dopo + prima[idx:]
    if capacita in ("cervello", "qa-multimodale") and qualita == "massima":
        nodi.sort(key=lambda n: 0 if n["id"] == "gemini-free" else 1)
    if capacita == "dev-vm" and cpu == "locale":
        nodi.sort(key=lambda n: 0 if n["provider"] == "interno" else 1)
    return nodi


def instrada(capacita: str, registro: RegistroQuote | None = None,
             uso: str = "commerciale", diritti_confermati: bool = False,
             lingua: str = "en", qualita: str = "risparmio",
             cpu: str = "locale", quantita: float | None = None) -> dict:
    """Sceglie il primo nodo attivo con quota, o spiega perche' nessuno.

    uso="commerciale" (default): esclude Kaggle (termini non commerciali),
    bozze/quarantena e i nodi con diritti output da confermare, salvo
    diritti_confermati=True esplicito dopo verifica terms/dashboard.
    lingua="en" default per audio-tts (italiano solo esplicito).
    qualita="risparmio" preserva la quota Gemini per la QA; "massima"
    la spende sul cervello. cpu="locale" preserva il credito Tesser.
    Provider Oracle/Anyscale/carta: mai, nemmeno in test-interno.
    """
    if capacita not in NODI:
        raise ValueError(f"capacita' sconosciuta: {capacita} "
                         f"(valide: {sorted(NODI)})")
    registro = registro or RegistroQuote()
    scartati = []
    for nodo in _catena(capacita, qualita, cpu):
        if provider_vietato(nodo):
            scartati.append(dict(nodo=nodo["id"], motivo=(
                "provider vietato: Oracle/Anyscale evitati da Mirko o "
                "carta obbligatoria, zero-spese")))
            continue
        if uso == "commerciale" and nodo["commerciale"] == "vietato":
            scartati.append(dict(nodo=nodo["id"], motivo=(
                "guard commerciale: termini non commerciali (Kaggle solo "
                "test interni) o bozza/quarantena, output non pubblicabile")))
            continue
        if (uso == "commerciale" and nodo["commerciale"] == "da-confermare"
                and not diritti_confermati):
            scartati.append(dict(nodo=nodo["id"], motivo=(
                "guard commerciale: diritti output da confermare in "
                "terms/dashboard prima di pubblicare; passare "
                "diritti_confermati=True solo dopo verifica")))
            continue
        if capacita == "audio-tts" and lingua not in nodo.get("lingue", ["en"]):
            scartati.append(dict(nodo=nodo["id"], motivo=(
                f"lingua {lingua} non supportata dal nodo "
                f"(voci inglesi default, italiano solo esplicito interno)")))
            continue
        # Guard audit unico (fail-closed): sconosciuti/non classificati
        # bloccati anche se la classificazione locale diceva "ok".
        gate = autorizza_chiamata(
            nodo["id"], uso=uso, quantita=None,
            diritti_confermati=diritti_confermati,
            automatico=nodo.get("stato") != "manuale")
        if not gate["ok"]:
            scartati.append(dict(nodo=nodo["id"],
                                 motivo=f"guard audit: {gate['motivo']}"))
            continue
        ok, motivo = registro.puo_usare(nodo, quantita)
        if ok:
            return dict(capacita=capacita, nodo=nodo["id"],
                        modello=nodo["modello"], quota=nodo["quota"],
                        costo_minuti=nodo["costo_minuti"],
                        residuo_minuti=registro.residuo(nodo),
                        unita=nodo.get("unita"),
                        residuo_unita=registro.residuo_unita(nodo),
                        commerciale=nodo["commerciale"], lingua=lingua,
                        nota=nodo["nota"], scartati=scartati,
                        esecuzione=False,
                        avviso="decisione di routing: l'esecuzione resta "
                               "al modulo nodo, qui niente rete")
        scartati.append(dict(nodo=nodo["id"], motivo=motivo))
    return dict(capacita=capacita, nodo=None, scartati=scartati,
                esecuzione=False,
                avviso="nessun nodo gratuito disponibile ora: aspettare "
                       "reset quota o attivare un nodo da-attivare; "
                       "mai ripiegare su servizi a pagamento")


def stato(registro: RegistroQuote | None = None) -> dict:
    """Stato completo in italiano: catene, nodi, quote, totali ledger."""
    registro = registro or RegistroQuote()
    catene = {}
    for capacita, nodi in NODI.items():
        catene[capacita] = [
            dict(nodo=n["id"], modello=n["modello"], quota=n["quota"],
                 stato=stato_nodo(n), attivo=nodo_attivo(n),
                 commerciale=n["commerciale"], unita=n.get("unita"),
                 residuo_unita=registro.residuo_unita(n),
                 costo_minuti=n["costo_minuti"],
                 residuo_minuti=registro.residuo(n), nota=n["nota"])
            for n in nodi]
    return dict(catene=catene, totali_ledger=ledger.totals(),
                regola="zero spese + guard commerciale (Kaggle/bozze vietati, diritti da confermare bloccati senza conferma esplicita, Oracle/Anyscale mai): niente carta, niente multi-account, "
                       "niente scraping vietato; nodi da-attivare mai "
                       "scelti finche' Mirko non li attiva")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in NODI:
        print(json.dumps(instrada(argv[0]), indent=1, ensure_ascii=False))
    else:
        print(json.dumps(stato(), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# --- Batch no-carta 2027-01-01: guard Neurons Cloudflare -----------------
# Workers AI: 10.000 Neurons/giorno gratis su ogni piano; su Workers Paid
# l'eccedenza e' fatturata ($0.011/1.000). Il piano AION risulta paid in
# wrangler (AION_CLOUDFLARE_PLAN), quindi il tetto interno e' obbligatorio:
# stimiamo i Neurons prima della chiamata e blocchiamo oltre 9.000/giorno.
NEURONS_GRATIS_GIORNO = 10_000
NEURONS_TETTO_AION = 9_000
# Stima prudente per modelli testo piccoli/medi (Neurons per 1M token):
# input ~4.100, output ~34.900 (classe Llama 3.1 8B, pricing CF 2026-12).
NEURONS_PER_M_INPUT = 4_100
NEURONS_PER_M_OUTPUT = 34_900


def stima_neurons(token_input: int, token_output_max: int) -> int:
    """Stima prudente Neurons di una chiamata Workers AI testo."""
    return int(token_input * NEURONS_PER_M_INPUT / 1_000_000
               + token_output_max * NEURONS_PER_M_OUTPUT / 1_000_000) + 1


def cf_puo_chiamare(neurons_usati_oggi: int, token_input: int,
                    token_output_max: int) -> tuple[bool, str]:
    """Guard anti-spesa: mai superare il tetto interno giornaliero."""
    stima = stima_neurons(token_input, token_output_max)
    if neurons_usati_oggi + stima > NEURONS_TETTO_AION:
        return False, (f"guard Neurons: usati {neurons_usati_oggi}, "
                       f"stima {stima}, tetto AION "
                       f"{NEURONS_TETTO_AION}/{NEURONS_GRATIS_GIORNO} "
                       "gratis; oltre si pagherebbe sul piano paid")
    return True, f"ok: stima {stima} Neurons entro tetto gratuito"
