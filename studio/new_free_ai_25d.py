"""Nuove IA/agenti gratis verificati 2027-01-01. Zero spese/carta.

Batch 3:
1 CLoD: 50 req/200k token + 5 immagini + 3 video/giorno, no carta.
2 Vaaya: 200k token/giorno + Kokoro EN 5k caratteri + Whisper 30min,
  GitHub >=90 giorni, no carta.
3 Perplexity Computer: $25 crediti account free, claim entro 31/1/2027,
  GitHub >=90 giorni, agente manuale Light, non API.

Regole: nodi da-attivare/manuali mai scelti in automatico; mai top-up,
billing, carta, multi-account o dati sensibili. Diritti commerciali
CLoD/Vaaya output: confermare nei terms/dashboard prima di pubblicare.
SambaNova rimosso: free no-carta chiuso 30/12/2026, pagamento richiesto.
Voci: ENGLISH default ovunque; italiano solo richiesta esplicita.
Grafica: siamo ancora lontani dal benchmark episodio intero. Push =
keyframe professionali CLoD/FLUX -> benchmark gate >=60 -> Gemini QA
>=70 -> Wan/CLoD segmenti -> QA per segmento -> rigenera solo bocciato.
Procedurale debole = bocciato, mai presentato come upgrade.
"""
from __future__ import annotations

NODI_NUOVI = {
    "clod": dict(stato="attivo-verificato", carta=False, quota="50 req/200k tok + 5 img + 3 video/giorno",
                 scadenza="free tier senza fine pubblicata; puo cambiare",
                 commerciale="da confermare terms/dashboard prima pubblicazione",
                 attivazione="collegato custom.clod 2027-01-01: models 81 HTTP 200, chat gemma-4-31b-it costo $0, immagine flux-1-schnell 720x1280 costo $0 saldo $0, flux-2-dev paid 402; video free da verificare; mai top-up $5"),
    "vaaya": dict(stato="attivo-verificato", carta=False, quota="200k tok/giorno + TTS EN 5k char + Whisper 30min",
                  scadenza="allowance giornaliera reset mezzanotte IST, puo cambiare/terminare con email",
                  commerciale="modelli open; confermare terms output",
                  attivazione="collegato custom.vaaya, check GitHub fatto da Mirko 2027-01-01: chat vaaya/free HTTP 200 (199.976 tok residui), TTS EN af_heart HTTP 200 (4.947 char residui), Whisper EN HTTP 200 (1.797s residui); mai credito/saldo"),
    "perplexity-computer": dict(stato="manuale", carta=False, quota="$25 crediti Light account free",
                  scadenza="claim entro 31/1/2027; scadenza crediti non pubblicata",
                  commerciale="uso agente manuale, output da verificare",
                  attivazione="perplexity.ai/auth/computer/github-trial GitHub >=90gg; auto-recharge OFF"),
}
VOCE_DEFAULT = {"lingua": "en", "kokoro": "af_heart", "piper": "en_US",
                "groq": "en", "vaaya": "kokoro-en",
                "italiano": "solo se Mirko lo chiede esplicitamente"}
GRAPHICS_PUSH = [
    "keyframe professionali (CLoD 5/giorno o FLUX/Z-Image quota)",
    "benchmark gate >=60: procedurale piatto bocciato",
    "Gemini QA multimodale >=70: mani/volti/identita/materiali",
    "segmenti Wan o CLoD video 3/giorno, una azione per beat",
    "QA per segmento, rigenera solo il bocciato",
    "finish 720x1280 60fps, voci EN, metadata EN",
]

def guard(nodo: str, *, carta: bool = False, topup: bool = False,
          billing: bool = False) -> tuple[bool, str]:
    if nodo not in NODI_NUOVI:
        return False, "nodo sconosciuto"
    if carta or topup or billing:
        return False, "bloccato: zero spese, niente carta/top-up/billing"
    return True, f"ok free/manual: {NODI_NUOVI[nodo]['quota']}"

if __name__ == "__main__":
    import json; print(json.dumps({"nodi": NODI_NUOVI, "voce": VOCE_DEFAULT,
                                   "graphics_push": GRAPHICS_PUSH}, indent=1, ensure_ascii=False))
