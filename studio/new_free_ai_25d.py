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
# Batch offerte Perplexity verificato ufficialmente 2027-01-02.
# Tutti da-attivare/manuali: mai auto-selezionati, mai carta/top-up.
OFFERTE_2027_01_02 = {
    "xpectrum": dict(stato="da-attivare", carta=False,
        quota="$10 credito signup una tantum; poi $0.001/esecuzione + modelli/terzi at cost, voce $0.015/min",
        scadenza="non pubblicata",
        commerciale="lawful business purposes; diritti output/modelli terzi da confermare prima pubblicazione",
        attivazione="xpectrum.dev/pricing account free no carta; API cloud.xpectrum.dev/v1; chiave solo link sicuro; stop prima esaurimento $10, mai carta/top-up",
        fonti=["https://xpectrum.dev/pricing","https://xpectrum.dev/terms"]),
    "tesser": dict(stato="attivo-verificato", carta=False,
        quota="$5 una tantum prima org; 3 VM small/standard, 1 membro; small $0.045/h standard $0.08/h solo awake",
        scadenza="nessuna data; finisce a credito esaurito",
        commerciale="codice resta utente; beta senza SLA/garanzie; CPU only, non GPU; box US",
        attivazione="ATTIVO custom.tesser org Mirko verificata 2027-01-02: usage HTTP200 Free grant500c spent0c overage=false; box small test OK 1CPU/3805MB rimossa subito awake2s spent0c; mai upgrade/carta; snapshot/export prima rimozione box",
        fonti=["https://tesser.sh/pricing","https://tesser.sh/docs/reference/rules","https://tesser.sh/terms"]),
    "next-u": dict(stato="manuale-da-verificare", carta=False,
        quota="120 crediti trial segnalati da Uneed ($1.20), primi 100/no carta non confermati ufficialmente; 1 credito=$0.01",
        scadenza="7 giorni segnalati da Uneed, da confermare in account",
        commerciale="NON verificato su terms ufficiali nextu.studio: output solo test finche diritti commerciali/upstream non confermati",
        attivazione="nextu.studio account; verifica saldo/scadenza/diritti in dashboard; MCP nextu.studio/api/mcp manuale; mai comprare crediti/carta",
        fonti=["https://nextu.studio/en/studio-guide","https://nextu.studio/en/guides/chatgpt-ad-creation","https://www.uneed.best/tool/next-u"]),
}
NEAR_MISS = {
    "videoo": dict(stato="quarantena", carta=False,
        quota="500 crediti/mese free segnalati; no-card non confermato",
        commerciale="conflitto: FAQ paid watermark-free commercial vs pricing free watermark-free; non pubblicare monetizzato finche chiarito",
        attivazione="solo test manuale dopo chiarimento scritto; mai carta"),
    "idea-grasp": dict(stato="quarantena", carta=False,
        quota="100 crediti EU/14 giorni segnalati da Perplexity",
        commerciale="da riverificare su fonte sicura prima attivazione",
        attivazione="non attivare in questo batch; mai carta/top-up"),
    "perplexity-computer": dict(stato="manuale", carta=False,
        quota="$25 Light gia claim Mirko 0/2500 usati",
        commerciale="diritti vendita/distribuzione output non chiari: ricerca/piani interni, verifica prima uso commerciale",
        attivazione="gia collegato GitHub, nessuna carta"),
}
def guard_offerta(nodo, *, carta=False, topup=False, billing=False,
                  pubblicazione_commerciale=False, credito_residuo_usd=None):
    reg={**OFFERTE_2027_01_02, **NEAR_MISS}
    if nodo not in reg: return False,"nodo sconosciuto"
    if carta or topup or billing: return False,"bloccato: zero spese, niente carta/top-up/billing"
    if pubblicazione_commerciale and nodo in {"next-u","videoo","idea-grasp","perplexity-computer"}:
        return False,"bloccato: diritti commerciali non verificati/chiariti"
    if credito_residuo_usd is not None and credito_residuo_usd<=0:
        return False,"bloccato: credito gratuito esaurito, mai ricarica"
    return True,f"ok {reg[nodo]['stato']}: {reg[nodo]['quota']}"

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
    import json; print(json.dumps({"nodi": NODI_NUOVI, "offerte": OFFERTE_2027_01_02,
                                   "near_miss": NEAR_MISS, "voce": VOCE_DEFAULT,
                                   "graphics_push": GRAPHICS_PUSH}, indent=1, ensure_ascii=False))
