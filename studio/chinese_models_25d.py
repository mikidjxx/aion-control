"""Modelli cinesi validi per AION: immagini ZeroGPU + video self-host.

Batch 3 (2027-01-02, ricerca Mirko verificata su fonti ufficiali):
1. Z-Image-Turbo + Qwen-Image(-2512/Edit-2511): Apache-2.0, demo
   ufficiali HF ZeroGPU, commerciali in Italia. Solo immagini.
2. Wan 2.2 / Wan-Animate-2 + SkyReels V3: pesi aperti self-host su
   GPU propria/futura; nessun hosted free commerciale senza carta.
3. Esclusi con motivo: Kling/Vidu/PixVerse/Hailuo (free non
   commerciale), MiniMax/Hunyuan (licenza esclude UE), Alibaba Model
   Studio (carta), BytePlus (contraddizione carta/termini).

Quota ZeroGPU CONDIVISA: 300 s/giorno account free (120 anonimo),
reset 24h dal primo uso, stessa per LTX/Wan/Z-Image/Qwen/RIFE.
Il planner qui sotto impedisce di bruciare la quota immagini
sottraendola all'hero shot LTX e al key-shot Wan.
Nessuna rete, nessuna inferenza: registro + guard + piano quota.
"""
from __future__ import annotations

QUOTA_ZEROGPU_S = 300          # account HF free; anonimo 120
RESET_ORE = 24                 # dal primo uso GPU, non mezzanotte
COSTO_LTX_HERO_S = 156         # default 832x1472 2s, xlarge 2x
COSTO_WAN_KEYSHOT_S = 75       # clip 3s misurata
COSTO_QWEN_MAX_S = 120         # prenotazione massima per chiamata
COSTO_ZIMAGE_S = 60            # misurato 2027-01-02: 60s richiesti

MODELLI = {
    "z-image-turbo": dict(
        tipo="immagine", stato="attivo-verificato", licenza="Apache-2.0",
        commerciale_it=True, carta=False,
        space="Tongyi-MAI/Z-Image-Turbo",
        host="tongyi-mai-z-image-turbo.hf.space",
        endpoint="/generate", vram_locale_gb=16,
        nota="6B, 8 step; host REGISTRATO verificato 2027-01-02 "
             "(60s richiesti vs 0s rimasti quota account); "
             "prova anonima personaggi fusi, usare prompt separati"),
    "qwen-image-2512": dict(
        tipo="immagine", stato="attivo-verificato", licenza="Apache-2.0",
        commerciale_it=True, carta=False,
        space="Qwen/Qwen-Image",
        host="qwen-qwen-image.hf.space", endpoint=None,
        vram_locale_gb=40,
        nota="20B; Edit-2511 per editing; prompt enhancer puo' "
             "chiamare DashScope lato server: disattivarlo; "
             "Qwen-Image 2.0 hosted NON e' pesi aperti, escluso"),
    "wan-animate-2": dict(
        tipo="video-self-host", stato="manuale",
        licenza="Apache-2.0", commerciale_it=True, carta=False,
        nota="animazione/sostituzione personaggio da driving "
             "video, non text-to-video; riferimento 8xA800 720p, "
             "2xA800 480p; solo GPU propria/futura, 0 hosted free"),
    "skyreels-v3": dict(
        tipo="video-self-host", stato="manuale",
        licenza="Skywork Community License",
        commerciale_it=True, carta=False,
        nota="R2V 14B 1-4 riferimenti 720p/24fps, estensione, "
             "avatar A2V 19B; commerciale con attribuzione + "
             "copia licenza + modifiche dichiarate; mai offrirlo "
             "come servizio internet senza review/registrazione"),
}

ESCLUSI = {
    "kling-free": "uso commerciale/watermark solo a pagamento",
    "vidu-free": "uso commerciale escluso nel piano free",
    "pixverse-free": "uso commerciale solo servizi pagati",
    "hailuo-free": "commerciale/no-watermark solo abbonati",
    "minimax-h3": "licenza esclude Unione Europea",
    "hunyuanvideo-1.5": "licenza esclude Unione Europea",
    "alibaba-model-studio": "prova gratuita richiede carta/PayPal",
    "byteplus-modelark": "no-carta contraddetto da termini pagamento",
    "dreamina": "quota Italia non esatta, diritti per piano/modello",
    "qwen-image-2.0": "hosted, non pesi aperti",
}


def piano_quota(hero_ltx=True, keyshot_wan=True, quota_s=QUOTA_ZEROGPU_S):
    """Ripartisce la quota ZeroGPU condivisa senza sforare."""
    riservato = 0
    voci = {}
    if hero_ltx:
        voci["ltx-hero"] = COSTO_LTX_HERO_S
        riservato += COSTO_LTX_HERO_S
    if keyshot_wan:
        voci["wan-keyshot"] = COSTO_WAN_KEYSHOT_S
        riservato += COSTO_WAN_KEYSHOT_S
    residuo = max(0, quota_s - riservato)
    voci["immagini-z-qwen"] = residuo
    return dict(quota_s=quota_s, riservato_s=riservato,
                residuo_immagini_s=residuo, voci=voci,
                qwen_possibile=residuo >= COSTO_QWEN_MAX_S,
                zimage_possibile=residuo >= COSTO_ZIMAGE_S,
                reset_ore=RESET_ORE)


def guard(modello, uso="commerciale", quota_residua_s=None,
          attribuzione=False, servizio_internet=False):
    """(ok, motivo) per un modello del registro o escluso."""
    if modello in ESCLUSI:
        return False, f"escluso: {ESCLUSI[modello]}"
    m = MODELLI.get(modello)
    if m is None:
        return False, "modello sconosciuto, non integrato"
    if uso == "commerciale" and not m["commerciale_it"]:
        return False, "licenza non commerciale in Italia"
    if modello == "skyreels-v3":
        if servizio_internet:
            return False, "Skywork: review/registrazione prima di servizio internet"
        if not attribuzione:
            return False, "Skywork: attribuzione+licenza obbligatorie"
    if m["tipo"] == "immagine" and quota_residua_s is not None:
        costo = COSTO_QWEN_MAX_S if modello.startswith("qwen") else COSTO_ZIMAGE_S
        if quota_residua_s < costo:
            return False, (f"quota ZeroGPU condivisa insufficiente: "
                           f"{quota_residua_s}s < {costo}s stimati")
    if m["tipo"] == "video-self-host":
        return True, "ok solo self-host GPU propria/futura, 0 hosted free"
    return True, "ok: gate benchmark + QA Gemini obbligatori"
