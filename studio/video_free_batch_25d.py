"""Batch video gratis 2027-01-02: LTX-2.5 ZeroGPU, Flow, Vids, agenti, Ovi.

Verificato su fonti ufficiali + schema live Space Lightricks/LTX-2.5
(/gradio_api/info, /run: prompt, image_path, height 1472, width 832,
duration 1-5s default 2, decoder conv, auto_len). Tentativo anonimo
2027-01-02: "ZeroGPU quota exceeded" -> serve token HF; l'host
lightricks-ltx-2-5.hf.space NON e' ancora registrato nel connettore
custom.huggingface (solo huggingface.co + Space Wan): reconnect con
host aggiunto, header X-HF-Authorization, mai token in chat/repo.

Guard duri: zero spese/carta, niente scraping Flow/Vids (nessuna API
gratuita pubblica), niente auto_len LTX (prenota 15s worst case),
licenza LTX commerciale solo ricavi < $10M/anno, watermark/diritti
Flow/Vids da verificare sull'output prima di pubblicare.
"""
from __future__ import annotations

LTX = dict(
    id="ltx25-zerogpu", space="Lightricks/LTX-2.5",
    host="lightricks-ltx-2-5.hf.space", endpoint="/run",
    quota_secondi_giorno=300, xlarge_moltiplicatore=2,
    default=dict(height=1472, width=832, duration_s=2.0, decoder="conv",
                 auto_len=False),
    # prenotazione stimata default: ~78s GPU -> ~156s quota xlarge
    prenotazione_default_secondi=78,
    licenza="LTX-2.x Community: commerciale gratis ricavi < $10M/anno",
    watermark="nessun watermark visibile dichiarato; verificare output",
    stato="da-attivare-host",  # token HF esiste, host Space da registrare
)
FLOW = dict(id="google-flow-manuale", crediti_giorno=50,
            clip="Veo 3.1 Lite 8s 720p = 10 crediti -> 5 clip/giorno",
            api=False, stato="manuale",
            note="refresh dalla prima generazione, no rollover; picco "
                 "14-17 UTC (15-18 Roma) free puo' essere bloccato; "
                 "SynthID invisibile sempre, watermark visibile da "
                 "controllare/disattivare se consentito; diritti "
                 "commerciali da Termini Google, verificare")
VIDS = dict(id="google-vids-manuale", clip_totali=25,
            scadenza="2027-01-31", api=False, stato="manuale",
            note="pool 25 (non confermato mensile: pianificare totale), "
                 "poi 4/mese; 3-15s 720/1080p; EEA: niente upload/"
                 "modifica AI di propri video; contraddizione help "
                 "(abbonamento Workspace) vs blog (personale): fidarsi "
                 "di vids.new; watermark/diritti da verificare")
AGENTI = {
    "dify-community": "Apache-2.0 MODIFICATA (multi-tenant/branding: "
                      "condizioni extra, non Apache pura); self-host "
                      "interno ok, mai rivendita hosted senza permesso",
    "n8n-community": "Sustainable Use License fair-code: interno/"
                     "personale/non commerciale, mai hosted a terzi",
    "langgraph": "MIT: orchestrazione interna libera",
    "google-adk": "Apache-2.0: framework libero, modello a parte",
}
OVI = dict(id="ovi-locale", licenza="Apache-2.0", vram_gb=32,
           vram_fp8_gb=24, clip="5-10s 960x960 24fps video+audio",
           stato="locale-gpu", nota="solo GPU propria >=24GB; VM senza "
           "GPU non lo esegue; nessun download pesi senza GPU pronta")
ESCLUSI = {"hunyuanvideo": "licenza esclude UE/Italia",
           "ltx-studio": "free solo personale, social monetizzati paid",
           "runway-free": "125 crediti una tantum + watermark",
           "vidu-kling-free": "watermark, commerciale nei paid",
           "kaggle": "termini non commerciali: solo test interni"}


def ltx_quota_costo(prenotazione_secondi: float) -> float:
    """Secondi di quota ZeroGPU consumati su xlarge (2x)."""
    return prenotazione_secondi * LTX["xlarge_moltiplicatore"]


def ltx_guard(duration_s=2.0, auto_len=False, quota_residua=300,
              prenotazione_secondi=78, ricavi_annui_usd=0,
              host_registrato=False, keyframe_promossa=False) -> dict:
    motivi = []
    if auto_len:
        motivi.append("auto_len vietato: prenota worst case 15s")
    if not 1.0 <= duration_s <= 5.0:
        motivi.append("durata fuori 1-5s dello Space")
    costo = ltx_quota_costo(prenotazione_secondi)
    if costo > quota_residua:
        motivi.append(f"quota insufficiente: servono ~{costo:.0f}s, "
                      f"residui {quota_residua}s")
    if ricavi_annui_usd >= 10_000_000:
        motivi.append("licenza LTX: sopra $10M serve accordo paid")
    if not host_registrato:
        motivi.append("host lightricks-ltx-2-5.hf.space da registrare "
                      "nel connettore HF (reconnect sicuro)")
    if not keyframe_promossa:
        motivi.append("solo keyframe promossa dal benchmark gate")
    return dict(ok=not motivi, motivi=motivi, costo_quota_secondi=costo,
                clip_giorno_stimate=int(300 // costo) if costo else 0)


def pacchetto_flow(prompt_en: str, titolo_en: str) -> dict:
    """Pacchetto manuale Flow: Mirko genera a mano, AION prepara tutto."""
    return dict(servizio="Google Flow (manuale, nessuna API)",
                modello="Veo 3.1 Lite", durata_s=8, risoluzione="720p",
                crediti=10, clip_giorno_max=5, prompt_en=prompt_en,
                titolo_en=titolo_en, orario="evita 15:00-18:00 Roma",
                checklist=["watermark visibile assente/disattivato",
                           "SynthID invisibile presente (ok, dichiarare AI)",
                           "niente testo nella scena, anatomia stabile",
                           "scarica e importa in AION per QA/finish 60fps",
                           "metadata EN + AI disclosure alla pubblicazione"],
                mai=["scraping/automazione UI", "account multipli",
                     "abbonamento/carta"])


def pacchetto_vids(prompt_en: str, titolo_en: str) -> dict:
    return dict(servizio="Google Vids (manuale, nessuna API)",
                scadenza=VIDS["scadenza"], pool_clip=25,
                prompt_en=prompt_en, titolo_en=titolo_en,
                checklist=["verifica su vids.new che l'offerta compaia",
                           "1080p portrait per hero shot importanti",
                           "EEA: niente upload propri video per edit AI",
                           "watermark e diritti commerciali da verificare "
                           "PRIMA di pubblicare monetizzato",
                           "scarica e importa in AION per QA/finish"],
                mai=["contare su 25/mese (pool totale prudente)",
                     "scraping/automazione UI", "abbonamento/carta"])


def agente_guard(nome: str, uso: str = "interno") -> dict:
    if nome not in AGENTI:
        return dict(ok=False, motivi=[f"agente sconosciuto {nome}"])
    motivi = []
    if uso == "hosted-terzi" and nome in ("dify-community", "n8n-community"):
        motivi.append(f"{nome}: licenza vieta hosted/rivendita a terzi")
    return dict(ok=not motivi, motivi=motivi, licenza=AGENTI[nome],
                regola="solo API ufficiali (LTX Space, modelli locali); "
                       "Flow/Vids mai automatizzati")
