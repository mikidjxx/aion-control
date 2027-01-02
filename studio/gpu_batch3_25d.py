"""Batch 3 GPU gratuite AION (verificato 2027-01-01): 3 nodi nuovi.

1. Agnes AI free/default: image+video API, solo RPM pubblicati
   (testo 20 effettivi, immagine 1K 20/2K 10, video 1). Quota
   giornaliera free NON pubblicata: i 4.000 img/giorno e 500s
   video/giorno sono Token Plan a pagamento, mai contati.
2. AMD Instinct Developer Cloud: $100 crediti introduttivi su
   domanda (~50h MI300X), scadenza 30 giorni dall'attivazione.
   ROCm, non CUDA. Mai aggiungere carta: se la console la chiede,
   il nodo resta spento.
3. Bytez Free: $1 crediti ogni 4 settimane, modelli open <=7B,
   1 richiesta concorrente, billing None. Auto-reload sempre OFF.

Regole dure: zero spese, niente carta, un account per persona,
niente chiavi multiple per aggirare i limiti (Agnes condivide il
pool per tipo di chiave), output Agnes senza rivendicazione di
proprieta' da parte di Agnes (terms app.agnes-ai.com/terms),
etichette IA mai rimosse. Voci inglesi di default se audio.
Il modulo NON chiama rete: guard e decisioni soltanto.
"""
from __future__ import annotations

NODI_BATCH3 = {
    "agnes-free": dict(
        quota="video 1 RPM effettivo; immagine 1K 20 RPM, 2K 10 RPM; "
              "testo 20 RPM; quota giornaliera free non pubblicata",
        tetto_aion_video_giorno=24,
        intervallo_video_secondi=60,
        stato="da-attivare",
        attivazione="account free Mirko, API key solo link sicuro, "
                    "mai Token Plan/carta; verifica prezzo $0 in "
                    "console prima del primo uso"),
    "amd-developer-cloud": dict(
        quota="$100 crediti introduttivi su domanda, ~50h MI300X, "
              "scadenza 30 giorni dall'attivazione",
        tetto_aion_video_giorno=0,
        stato="da-attivare-domanda",
        attivazione="AMD AI Developer Program + form crediti con "
                    "use case AION open-source; attivare solo a "
                    "workload ROCm pronto; mai carta/pay-as-you-go"),
    "bytez-free": dict(
        quota="$1 crediti ogni 4 settimane, open <=7B, 1 concorrente, "
              "billing None; 7B a $0,000072/s = ~3,86h inferenza",
        tetto_aion_video_giorno=0,
        stato="da-attivare-verificare",
        attivazione="account free Mirko, key solo link sicuro, "
                    "auto-reload OFF, mai carta; termini commerciali "
                    "da confermare in console prima di pubblicare"),
}

# Scartati in questo batch, con motivo legale/pratico (mai riattivare
# senza nuova verifica ufficiale).
SCARTATI_BATCH3 = {
    "scigantic": "T4 spot 2x60min/giorno ma terms: compute solo per "
                 "lavoro scientifico/analisi dati, non render cartoon",
    "databricks-free": "GPU limitate dopo verifica LinkedIn ma "
                       "uso non commerciale esplicito",
    "marimo-molab": "GPU solo accademici verificati/caso per caso; "
                    "vietato uso come sandbox generica",
    "nvidia-nim": "fino a 40 RPM ma free solo per prototipare, "
                  "non produzione",
    "github-models": "ritirato 2026-07-30",
    "mistral-api": "free API rimossa nov 2026, serve billing",
    "vercel-ai-gateway": "$5/mese ma metodo di pagamento richiesto",
    "zhipu-bigmodel": "modelli Flash free ma signup/real-name Cina, "
                      "uso commerciale free incerto",
    "siliconflow": "modelli free/Kolors ma real-name Cina sul sito "
                   "principale, limiti free non pubblicati",
}


def agnes_puo_video(secondi_da_ultimo: float, video_oggi: int) -> tuple[bool, str]:
    """Guard Agnes: 1 RPM effettivo + tetto prudente AION 24/giorno.

    Il tetto giornaliero e' nostro, non di Agnes (quota free non
    pubblicata): protegge account e coda da abusi involontari.
    """
    nodo = NODI_BATCH3["agnes-free"]
    if video_oggi >= nodo["tetto_aion_video_giorno"]:
        return False, (f"tetto AION Agnes {nodo['tetto_aion_video_giorno']} "
                       "video/giorno raggiunto (quota free Agnes non "
                       "pubblicata: prudenza, niente Token Plan)")
    if secondi_da_ultimo < nodo["intervallo_video_secondi"]:
        return False, (f"Agnes video 1 RPM: aspetta "
                       f"{nodo['intervallo_video_secondi'] - secondi_da_ultimo:.0f}s")
    return True, "ok: 1 segmento Agnes, poi QA per segmento"


def bytez_ore_inferenza(crediti_usd: float = 1.0) -> float:
    """Ore di inferenza open 7B acquistabili coi crediti free."""
    return round(crediti_usd / 0.000072 / 3600, 2)


def amd_scaduto(giorni_da_attivazione: float) -> bool:
    return giorni_da_attivazione > 30


def stato() -> dict:
    return dict(nodi=NODI_BATCH3, scartati=SCARTATI_BATCH3,
                regola="zero spese/carta; nodi da-attivare mai scelti "
                       "finche' Mirko non li attiva; voci EN default")
