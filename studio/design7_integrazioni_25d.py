"""Integrazioni recenti da mostrare nel redesign Design-7 di AION CONTROL.

Mirko (2027-01-02): lo zip con le 7 schermate e' il modello di grafica e
funzionalita'; le cose integrate di recente le aggiungiamo noi dentro quel
modello, senza stravolgerlo. Quandela e' stato rimosso su sua richiesta
(PR #443) e NON deve ricomparire in nessuna schermata.

Ogni voce dice: dove va nelle 7 schermate, stato reale verificato, quota,
guard anti-spesa e azione richiesta a Mirko (mai segreti in chat).
Stati onesti: attivo-verificato / da-attivare / manuale / quarantena /
bloccato-zero-crediti. Mai badge LIVE finti.
"""

SCHERMATE = (
    "01-inizia-qui", "02-crea-video", "03-motore-live", "04-importa",
    "05-pubblica", "06-libreria", "07-canali-statistiche",
)

# Sezione sidebar "Altri strumenti" del design: qui vive la maggior parte.
SEZIONE_CERVELLI_GPU = "altri-strumenti/cervelli-e-gpu"

INTEGRAZIONI = [
    # --- Cervelli (brain / QA / metadata) ---
    dict(id="gemini-famiglia", nome="Gemini (Mirko + sorella + fratello)",
         categoria="cervello", stato="attivo-verificato",
         quota="free, cap prudente 400 richieste/giorno ciascuno",
         ruolo="storyboard, QA multimodale keyframe, metadata",
         guard="niente billing; dati sensibili mai (free tier puo' migliorare i prodotti Google)",
         schermate=[SEZIONE_CERVELLI_GPU, "02-crea-video", "03-motore-live"],
         azione_mirko="nessuna"),
    dict(id="groq", nome="Groq", categoria="cervello",
         stato="attivo-verificato", quota="100 richieste/giorno, cap AION 90",
         ruolo="riserva cervello, Whisper, TTS",
         guard="solo modelli free; stop a quota esaurita",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),
    dict(id="openrouter", nome="OpenRouter free", categoria="cervello",
         stato="attivo-verificato", quota="50 richieste/giorno solo :free",
         ruolo="riserva cervello", guard="max_price=0, nessun fallback a pagamento",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),
    dict(id="clod", nome="CLoD", categoria="cervello-immagini",
         stato="attivo-verificato",
         quota="50 richieste/200k token + 5 immagini/giorno (video free da verificare)",
         ruolo="keyframe benchmark FLUX.1 schnell 720x1280, cervello riserva",
         guard="modelli a pagamento bloccati (flux-2-dev = 402); diritti commerciali da confermare prima di pubblicare",
         schermate=[SEZIONE_CERVELLI_GPU, "02-crea-video"],
         azione_mirko="nessuna"),
    dict(id="vaaya", nome="Vaaya", categoria="cervello-voce",
         stato="attivo-verificato",
         quota="200k token/giorno, TTS inglese 5.000 caratteri/giorno, Whisper 30 min/giorno",
         ruolo="riserva cervello + voce inglese Kokoro + trascrizione",
         guard="solo :free; mai credito/carta; voci default inglese",
         schermate=[SEZIONE_CERVELLI_GPU, "altri-strumenti/voce"],
         azione_mirko="nessuna"),
    dict(id="perplexity-computer", nome="Perplexity Computer",
         categoria="ricerca", stato="manuale",
         quota="2.500 crediti una tantum, Light mode, niente carta",
         ruolo="ricerca interna e piani (non API/GPU)",
         guard="diritti output commerciali non chiari: solo uso interno; niente auto-refill",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="lancia le ricerche a mano"),

    # --- GPU / video generativo ---
    dict(id="ltx-25-zerogpu", nome="LTX-2.5 ufficiale (HF ZeroGPU)",
         categoria="gpu-video", stato="da-attivare",
         quota="300 s GPU/giorno; xlarge 2x = circa 1 hero shot/giorno da 2 s",
         ruolo="shot hero con audio sincronizzato da keyframe promossa",
         guard="mai auto_len; licenza commerciale ricavi < 10M USD; solo keyframe sopra gate benchmark",
         schermate=[SEZIONE_CERVELLI_GPU, "02-crea-video", "03-motore-live"],
         azione_mirko="reconnect HF sicuro con host dello Space LTX"),
    dict(id="wan-zerogpu", nome="Wan 2.2 (HF ZeroGPU)",
         categoria="gpu-video", stato="attivo-verificato",
         quota="condivide i 300 s/giorno ZeroGPU (circa 75 s quota per clip 3 s)",
         ruolo="segmenti video da keyframe, finishing interno 720x1280 60fps",
         guard="quota guard prima di ogni job; download pulito senza header auth",
         schermate=[SEZIONE_CERVELLI_GPU, "03-motore-live"],
         azione_mirko="nessuna"),
    dict(id="google-flow", nome="Google Flow", categoria="video-manuale",
         stato="manuale", quota="50 crediti/giorno = 5 clip Veo Lite 8 s 720p",
         ruolo="volume giornaliero clip (pacchetto prompt pronto)",
         guard="nessuna API: mai scraping; evita 15:00-18:00 Roma; SynthID presente",
         schermate=["02-crea-video", "05-pubblica"],
         azione_mirko="genera e carica a mano dal pacchetto"),
    dict(id="google-vids", nome="Google Vids", categoria="video-manuale",
         stato="manuale", quota="25 clip totali entro 31 gen 2027, fino a 1080p",
         ruolo="shot 1080p importanti (pacchetto pronto)",
         guard="EEA: niente upload/edit AI propri; diritti/watermark da verificare",
         schermate=["02-crea-video", "05-pubblica"],
         azione_mirko="genera e carica a mano dal pacchetto"),
    dict(id="kaggle-famiglia", nome="Kaggle (3 account famiglia)",
         categoria="gpu-test", stato="quarantena",
         quota="circa 30 h GPU/settimana ciascuno, sblocco account da riverificare",
         ruolo="SOLO test interni (LoRA, prove Wan)",
         guard="termini non commerciali: output mai in episodi pubblicabili",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),
    dict(id="lightning", nome="Lightning AI", categoria="gpu",
         stato="bloccato-zero-crediti",
         quota="wallet 0,00: nessuna ora GPU gratuita al momento",
         ruolo="priorita' GPU commerciale se arrivano crediti free senza carta",
         guard="router non seleziona mai GPU/Model API a wallet zero; auto-reload OFF",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna (niente carta)"),
    dict(id="tesser", nome="Tesser", categoria="dev-vm",
         stato="attivo-verificato", quota="credito free 5 USD, speso 0",
         ruolo="VM CPU di sviluppo/test (non GPU)",
         guard="limite spesa 5 USD; box spente quando non servono",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),

    # --- Programmi e ambienti di sviluppo ---
    dict(id="programmi-gratuiti", nome="Programmi gratuiti (darktable, Tiled, Shotcut/MLT, LDtk)",
         categoria="programmi", stato="attivo-verificato",
         quota="installati e provati headless nella VM",
         ruolo="grade, layout livelli, montaggio, mappe dentro la pipeline",
         guard="solo licenze libere; Krita/OpenToonz/Natron/Ardour/OBS manuali su PC",
         schermate=[SEZIONE_CERVELLI_GPU, "altri-strumenti/disegna"],
         azione_mirko="nessuna"),
    dict(id="ambienti-sviluppo", nome="Ambienti di sviluppo (JupyterLite, devcontainer, Nix, Podman)",
         categoria="dev", stato="attivo-verificato",
         quota="JupyterLite/Pyodide statico; Codespaces cap 10 core-hour/sessione",
         ruolo="notebook episodi, QA, sviluppo riproducibile",
         guard="WebContainers/StackBlitz quarantena (free solo open-source, AION commerciale); Codespaces mai render farm",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),
    dict(id="agenti-workflow", nome="Agenti workflow (LangGraph, Google ADK; Dify/n8n solo interni)",
         categoria="agenti", stato="attivo-verificato",
         quota="librerie interne MIT/Apache",
         ruolo="orchestrazione episodi: grafo con checkpoint, guardrail, trace locale",
         guard="Dify Apache modificata e n8n Sustainable Use: mai hosted/rivenduti",
         schermate=[SEZIONE_CERVELLI_GPU, "03-motore-live"],
         azione_mirko="nessuna"),

    # --- Quantum (Quandela rimosso, non ricompare) ---
    dict(id="qbraid", nome="qBraid", categoria="quantum",
         stato="attivo-verificato",
         quota="simulatore free 100 job/giorno; job Bell completato costo 0",
         ruolo="ottimizzazione combinatoria sperimentale vs baseline classica",
         guard="solo simulatore free pricing 0; QPU a pagamento bloccati; auto-switch crediti OFF",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),
    dict(id="open-quantum", nome="Open Quantum", categoria="quantum",
         stato="da-attivare", quota="credito Spark 50 USD, rinnovabile ogni 90 giorni",
         ruolo="QPU reali per esperimenti di ottimizzazione",
         guard="tier pubblico non riservato: mai dati sensibili/proprietari; niente top-up",
         schermate=[SEZIONE_CERVELLI_GPU],
         azione_mirko="registrazione + Client ID/Secret nel vault sicuro"),
    dict(id="pasqal-eurohpc", nome="Pasqal Explorer + EuroHPC",
         categoria="quantum", stato="manuale",
         quota="emulatore free Pasqal; EuroHPC su bando mensile",
         ruolo="emulazione e candidatura QPU istituzionale",
         guard="pacchetto EuroHPC pronto; verifica scadenze prima di inviare",
         schermate=[SEZIONE_CERVELLI_GPU],
         azione_mirko="candidatura manuale se vuole"),
    dict(id="iqm-qollab", nome="IQM Starter + Qollab", categoria="quantum",
         stato="quarantena",
         quota="IQM fino a 30 crediti/mese solo ricerca/test; Qollab crediti contraddetti",
         ruolo="solo test/ricerca, mai produzione commerciale",
         guard="guard blocca uso commerciale IQM; Qollab richiede saldo reale verificato",
         schermate=[SEZIONE_CERVELLI_GPU], azione_mirko="nessuna"),
]

ESCLUSI = [
    dict(id="quandela", motivo="rimosso su richiesta di Mirko (PR #443): non mostrare in nessuna schermata"),
    dict(id="oracle", motivo="Mirko: 'oracle evitiamo' (carta/registrazione)"),
    dict(id="anyscale", motivo="Mirko: 'proviamo gemini non funziona anyscale'"),
    dict(id="xpectrum", motivo="Mirko: 'xpectrum non si puo'"),
    dict(id="hunyuan-minimax", motivo="licenze escludono UE/Italia"),
]


def per_schermata(schermata):
    return [i for i in INTEGRAZIONI if schermata in i["schermate"]]


def riepilogo_stati():
    out = {}
    for i in INTEGRAZIONI:
        out[i["stato"]] = out.get(i["stato"], 0) + 1
    return out


if __name__ == "__main__":
    print("integrazioni:", len(INTEGRAZIONI), riepilogo_stati())
    for s in list(SCHERMATE) + [SEZIONE_CERVELLI_GPU]:
        print(s, "->", [i["id"] for i in per_schermata(s)])
