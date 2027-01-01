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

# Capacita' -> catena di fallback ordinata (primo = preferito).
# provider = chiave in ledger.PROVIDERS (o "interno" per la CPU della VM).
NODI = {
    # immagini professionali: keyframe benchmark (gate >= 60) o bozze
    "immagine-benchmark": [
        dict(id="hf-flux", provider="hf-zerogpu", modello="FLUX.2 klein 4B / Z-Image Turbo (Space ZeroGPU, Apache-2.0)",
             quota="5 min/giorno condivisi con Wan", costo_minuti=1.0,
             nota="keyframe finali via image_node_router_25d (quota guard secondi, licenze, dry-run): pochi, buoni, poi gate benchmark"),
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
             quota="5 crediti signup no carta una tantum (~9h T4); +25 con carta vietato", costo_minuti=2.0,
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
        dict(id="wan-zerogpu", provider="hf-zerogpu", modello="Wan2.2 I2V A14B fp8 (wan_zerogpu_node_25d)",
             quota="5 min/giorno; 1 clip 3s ~75s di quota", costo_minuti=1.25,
             nota="key-shot: max 1 per run (QuotaGuard del nodo)"),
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
             quota="5 crediti signup no carta una tantum (~9h T4); wallet da verificare", costo_minuti=6.0,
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
             quota="free rate-limited", costo_minuti=0.0, stato="da-verificare",
             nota="riserva cervello: solo modelli gratuiti, mai fallback "
                  "a pagamento; non ancora nel ledger GPU"),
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
        dict(id="interno-cpu", provider="interno", modello="pipeline AION interna",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "quantum-optimizer": [
        dict(id="classico-annealing", provider="interno", modello="QUBO simulated annealing interno (quantum_25d)",
             quota="illimitata VM", costo_minuti=0.0,
             nota="baseline obbligatoria: QPU mai render/video, solo ottimizzazione combinatoria"),
        dict(id="quandela-explorer", provider=None, stato="da-attivare",
             modello="Quandela Cloud Explorer QPU fotonica Belenos/Ascella",
             quota="600 s QPU/mese + 200 crediti job/shot, no carta", costo_minuti=0.0,
             nota="priorita commerciale interna; guard quantum_quandela_25d: no rivendita/terzi/training AI, max 300s/job, 1 in attesa, stato hardware live prima del job; mai crediti acquistati"),
        dict(id="open-quantum-public", provider=None, stato="da-attivare",
             modello="Open Quantum Public QPU IonQ/Rigetti/IQM/AQT",
             quota="$50 Spark/90 giorni no carta, scadenza 90d claim", costo_minuti=0.0,
             nota="SOLO circuiti non sensibili pubblici; costo stimato e conferma; mai top-up/carta; attribuzione"),
        dict(id="eurohpc-quantum", provider=None, stato="manuale",
             modello="EuroHPC Quantum Access Pilot UE",
             quota="gratis se approvato, cut-off mensili, 3/6 mesi", costo_minuti=0.0,
             nota="candidatura industria Italia; pacchetto quantum_25d; non self-service"),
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
             nota="verificato 2027-01-02: piano Free, crediti 0, autoSwitchToCredits OFF, Bell 100 shot costo 0; QPU/paid bloccati"),
        dict(id="pasqal-emu-free", provider=None, stato="da-attivare",
             modello="Pasqal Explorer EMU_FREE analogico CPU",
             quota="free, max 10 concorrenti, bassa priorita'", costo_minuti=0.0,
             nota="solo emulatore; FRESNEL contratto fuori; login/service account + project ID"),
        dict(id="classico-annealing", provider="interno", modello="simulatore/classico interno",
             quota="illimitata VM", costo_minuti=0.0, nota="fallback sempre"),
    ],
    "upscale-interp": [
        dict(id="lightning-rife-esrgan", provider="lightning-ai-starter", modello="RIFE + Real-ESRGAN su T4/L4 Lightning",
             quota="crediti starter una tantum no carta", costo_minuti=3.0,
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
}

# Stati ledger che rendono un nodo utilizzabile in automatico.
STATI_ATTIVI = {"attivo", "attivo-verificato", "attivo-bozze",
                "token-verificato"}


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
    """Registro locale d'uso giornaliero (minuti di quota per nodo).

    Stesso principio del QuotaGuard Wan: niente sprechi di quota gratuita,
    il guard blocca prima di bruciare il budget del giorno.
    """

    def __init__(self, percorso: str | None = None,
                 tetti_minuti_giorno: dict | None = None):
        self.percorso = percorso or os.path.expanduser(
            "~/workspace/aion-free-ai-quota.json")
        # tetti prudenti sotto le quote reali: margine per retry/manualita'
        self.tetti = tetti_minuti_giorno or {
            "hf-flux": 2.0, "wan-zerogpu": 2.5, "hf-rife-esrgan": 0.5,
        }

    def _oggi(self) -> str:
        return time.strftime("%Y-%m-%d")

    def _leggi(self) -> dict:
        try:
            with open(self.percorso) as f:
                return json.load(f)
        except Exception:
            return {}

    def usato_oggi(self, nodo_id: str) -> float:
        return float(self._leggi().get(self._oggi(), {}).get(nodo_id, 0.0))

    def residuo(self, nodo: dict) -> float | None:
        """Minuti residui oggi, None se il nodo non ha tetto locale."""
        tetto = self.tetti.get(nodo["id"])
        if tetto is None:
            return None
        return round(tetto - self.usato_oggi(nodo["id"]), 2)

    def puo_usare(self, nodo: dict) -> tuple[bool, str]:
        if not nodo_attivo(nodo):
            return False, (f"nodo {nodo['id']} non attivo "
                           f"(stato ledger: {stato_nodo(nodo)})")
        residuo = self.residuo(nodo)
        if residuo is not None and residuo < nodo["costo_minuti"]:
            return False, (f"quota giornaliera {nodo['id']} esaurita: "
                           f"residuo {residuo} min, costo "
                           f"{nodo['costo_minuti']} min")
        return True, "ok"

    def registra(self, nodo: dict) -> None:
        dati = self._leggi()
        giorno = dati.setdefault(self._oggi(), {})
        giorno[nodo["id"]] = round(
            float(giorno.get(nodo["id"], 0.0)) + nodo["costo_minuti"], 2)
        os.makedirs(os.path.dirname(self.percorso) or ".", exist_ok=True)
        with open(self.percorso, "w") as f:
            json.dump(dati, f, indent=1)


def instrada(capacita: str, registro: RegistroQuote | None = None,
             uso: str = "commerciale") -> dict:
    """Sceglie il primo nodo attivo con quota, o spiega perche' nessuno.

    uso="commerciale" (default, episodi pubblicabili AION): esclude i
    nodi Kaggle, i cui termini impongono uso interno/personale/
    non-commerciale. uso="test-interno" li riammette per prove.
    """
    if capacita not in NODI:
        raise ValueError(f"capacita' sconosciuta: {capacita} "
                         f"(valide: {sorted(NODI)})")
    registro = registro or RegistroQuote()
    scartati = []
    for nodo in NODI[capacita]:
        if uso == "commerciale" and str(nodo.get("provider") or "").startswith("kaggle"):
            scartati.append(dict(nodo=nodo["id"], motivo=(
                "guard commerciale: termini Kaggle solo uso interno/"
                "personale/non-commerciale, output non pubblicabile")))
            continue
        ok, motivo = registro.puo_usare(nodo)
        if ok:
            return dict(capacita=capacita, nodo=nodo["id"],
                        modello=nodo["modello"], quota=nodo["quota"],
                        costo_minuti=nodo["costo_minuti"],
                        residuo_minuti=registro.residuo(nodo),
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
                 costo_minuti=n["costo_minuti"],
                 residuo_minuti=registro.residuo(n), nota=n["nota"])
            for n in nodi]
    return dict(catene=catene, totali_ledger=ledger.totals(),
                regola="zero spese + guard commerciale Kaggle (solo test interni): niente carta, niente multi-account, "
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
