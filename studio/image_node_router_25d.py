"""Router nodi immagine AION: FLUX.2 klein 4B / Z-Image Turbo, zero spese.

Batch 2 (2027-01-01). Estende free_ai_router_25d (catene generiche) con i
nodi immagine veri, licenze verificate sulle model card ufficiali:

- black-forest-labs/FLUX.2-klein-4B (distilled 4 step, multi-reference
  editing) e FLUX.2-klein-base-4B (training LoRA): Apache-2.0, uso
  commerciale libero. Lo Space ufficiale e' gia' usato da
  src/hf-motion.mjs (drawScene, endpoint "infer"): qui gli stessi input.
- Tongyi-MAI/Z-Image-Turbo (6B, 8 NFE, guidance 0): Apache-2.0. Space
  ufficiale Tongyi-MAI/Z-Image-Turbo su ZeroGPU; schema endpoint NON
  verificato da qui, va scoperto da /config prima di chiamarlo.
- BLOCCATI per licenza: FLUX.2 klein 9B / FLUX.2 dev / FLUX.1 dev
  (FLUX Non-Commercial: pesi non usabili commercialmente), Hunyuan e
  MiniMax (licenze con esclusioni UE). Il router li rifiuta per nome,
  anche se un mirror li dichiara liberi: la licenza viaggia coi pesi.
- HF Inference Providers NON e' gratuito per account free: crediti
  mensili "None" (verificato dic 2026 sulle fonti pricing HF), serve
  PRO o crediti comprati. Nodo presente ma bloccato zero-spese: mai
  scelto in automatico, niente carta per sbaglio.

Quota ZeroGPU: 5 min/giorno free condivisi tra TUTTI gli Space (Wan
incluso). Il guard riserva secondi prima della chiamata e blocca se il
residuo dichiarato non basta: con ~22s residui (2027-01-01 sera) una
generazione immagine NON parte, si fa dry-run onesto e si aspetta il
reset. Niente retry su errore quota, niente multi-account.

Il router decide e prepara il payload; l'esecuzione reale richiede
execute=True esplicito, HF_TOKEN da env/secret (mai in chat/log) e quota
sufficiente. Dalla VM Muse il token del connettore custom.huggingface
vale solo sugli host registrati (huggingface.co + Space Wan): per lo
Space klein serve il secret del Worker (gia' in produzione in
hf-motion.mjs) o un reconnect del connettore con l'host aggiunto.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

try:
    from audit_fix_guard_25d import autorizza_chiamata, filtra_candidati, LedgerQuote
except Exception:  # pragma: no cover
    from studio.audit_fix_guard_25d import (  # type: ignore
        autorizza_chiamata, filtra_candidati, LedgerQuote)

# --- Licenze verificate 2027-01-01 (model card ufficiali HF) -------------
MODELLI = {
    "flux2-klein-4b": dict(
        repo="black-forest-labs/FLUX.2-klein-4B", licenza="Apache-2.0",
        uso="inferenza distilled 4 step, multi-reference editing (identita')",
        commerciale=True),
    "flux2-klein-base-4b": dict(
        repo="black-forest-labs/FLUX.2-klein-base-4B", licenza="Apache-2.0",
        uso="training LoRA (base undistilled); adapter riusabile sul distilled",
        commerciale=True),
    "z-image-turbo": dict(
        repo="Tongyi-MAI/Z-Image-Turbo", licenza="Apache-2.0",
        uso="inferenza 8 step guidance 0, solo testo (niente reference)",
        commerciale=True),
    "z-image": dict(
        repo="Tongyi-MAI/Z-Image", licenza="Apache-2.0",
        uso="base fine-tunabile; LoRA Turbo solo con training adapter ostris",
        commerciale=True),
}

BLOCCATI = {
    "flux2-klein-9b": "FLUX Non-Commercial License: pesi non commerciali",
    "flux2-klein-base-9b": "FLUX Non-Commercial License: pesi non commerciali",
    "flux2-dev": "FLUX Non-Commercial License: pesi non commerciali",
    "flux1-dev": "FLUX.1 dev Non-Commercial License",
    "hunyuan": "licenza con esclusione UE/Italia",
    "minimax": "licenza con esclusione UE",
}


def modello_consentito(nome: str) -> tuple[bool, str]:
    """True solo per i modelli Apache-2.0 verificati; il resto e' fuori."""
    chiave = re.sub(r"[^a-z0-9]", "", nome.lower())
    for bloccato, motivo in BLOCCATI.items():
        if re.sub(r"[^a-z0-9]", "", bloccato) in chiave:
            return False, f"{nome}: BLOCCATO - {motivo}"
    for consentito, info in MODELLI.items():
        if re.sub(r"[^a-z0-9]", "", consentito) in chiave:
            return True, f"{info['repo']}: {info['licenza']} - {info['uso']}"
    return False, f"{nome}: licenza non verificata, non entra nel router"


# --- Nodi immagine ---------------------------------------------------------
# quota_reserve_s: secondi ZeroGPU riservati prima della chiamata. La
# durata allocata dallo Space non e' pubblicata: riserva prudente, meglio
# bloccare un run che bruciare l'ultimo residuo su un errore quota.
NODI = [
    dict(id="hf-zerogpu-klein4b", modello="flux2-klein-4b",
         space="black-forest-labs/FLUX.2-klein-4B",
         host="black-forest-labs-flux-2-klein-4b.hf.space",
         endpoint="infer", reference=True, quota_reserve_s=45,
         nota="identita' via multi-reference; stessi input di "
              "src/hf-motion.mjs drawScene (gia' in produzione)"),
    dict(id="hf-zerogpu-zimage-turbo", modello="z-image-turbo",
         space="Tongyi-MAI/Z-Image-Turbo",
         host="tongyi-mai-z-image-turbo.hf.space",
         endpoint="generate", schema_da_verificare=True,
         reference=False, quota_reserve_s=45,
         nota="testo->immagine veloce; endpoint /generate con input "
              "prompt/resolution/random_seed da fonti pubbliche, schema "
              "completo da leggere da /config prima del primo uso"),
    dict(id="ai-horde-zimage", modello="z-image-turbo",
         space=None, host="aihorde.net", endpoint="generate/async",
         reference=False, quota_reserve_s=0,
         nota="fallback esistente src/horde-draw.mjs: coda volontari, "
              "prompt anonimi pubblici (niente di privato), niente reference"),
    dict(id="kaggle-klein4b-lora", modello="flux2-klein-4b",
         space=None, host=None, endpoint=None,
         reference=True, quota_reserve_s=0,
         nota="pesi+LoRA identita' su Kaggle T4: attivo solo con LoRA "
              "allenato e account Kaggle sbloccato (oggi troppo nuovo)"),
    dict(id="local-cpu-klein4b", modello="flux2-klein-4b",
         space=None, host=None, endpoint=None,
         reference=True, quota_reserve_s=0,
         nota="studio/draw.py esistente: CPU VM/PC, ~2 min/scena, 15GB RAM"),
    dict(id="hf-inference-providers", modello="flux2-klein-4b",
         space=None, host="router.huggingface.co", endpoint=None,
         reference=False, quota_reserve_s=0, bloccato_zero_spese=True,
         nota="NON gratuito per account free (crediti mensili: None); "
              "solo con crediti/PRO scelti da Mirko, mai in automatico"),
    dict(id="procedural-layout", modello=None,
         space=None, host=None, endpoint=None,
         reference=False, quota_reserve_s=0, solo_layout=True,
         nota="solo layout/animatic: il benchmark gate lo boccia come "
              "keyframe finale (24.9/100 misurato)"),
]

NEGATIVE = ("flat vector, cel shading, hard ink outline, deformed anatomy, "
            "extra characters, repeated face, wrong species, text, "
            "watermark, logo")
VINCOLI = ("single character only, stable anatomy and identity, no extra "
           "characters, no repeated faces, no text or signs, 3d animated "
           "film render, soft cinematic lighting, detailed materials")


class QuotaGuard:
    """Riserva quota ZeroGPU prima di spendere: blocca, non spera.

    seconds_left va dichiarato dal chiamante (endpoint quota HF o errore
    quota precedente): se e' ignoto (None) il guard blocca l'esecuzione
    reale e lascia solo il dry-run, perche' indovinare brucia i 5 min.
    """

    def __init__(self, seconds_left=None, reset_in_s=None,
                 max_per_run=2, state_path=None):
        self.seconds_left = seconds_left
        self.reset_in_s = reset_in_s
        self.max_per_run = max_per_run
        self.used_this_run = 0
        self.state_path = state_path

    def puo_spendere(self, reserve_s: float) -> tuple[bool, str]:
        if self.used_this_run >= self.max_per_run:
            return False, (f"guard: gia' {self.used_this_run} immagini in "
                           f"questo run (max {self.max_per_run})")
        if reserve_s <= 0:
            return True, "nodo senza quota ZeroGPU"
        if self.seconds_left is None:
            return False, ("quota ZeroGPU residua ignota: esecuzione "
                           "bloccata, solo dry-run finche' non e' nota")
        if self.seconds_left < reserve_s:
            reset = (f", reset tra ~{self.reset_in_s / 3600:.1f}h"
                     if self.reset_in_s else "")
            return False, (f"quota ZeroGPU insufficiente: residui "
                           f"~{self.seconds_left:.0f}s, riserva richiesta "
                           f"{reserve_s:.0f}s{reset}")
        return True, (f"quota ok: residui ~{self.seconds_left:.0f}s, "
                      f"riserva {reserve_s:.0f}s")

    def registra(self, reserve_s: float, nodo_id: str) -> None:
        self.used_this_run += 1
        if self.seconds_left is not None and reserve_s > 0:
            self.seconds_left = max(0.0, self.seconds_left - reserve_s)
        if self.state_path:
            stato = {}
            if os.path.exists(self.state_path):
                try:
                    stato = json.load(open(self.state_path))
                except Exception:
                    stato = {}
            giorno = time.strftime("%Y-%m-%d")
            voce = stato.setdefault(giorno, [])
            voce.append(dict(nodo=nodo_id, reserve_s=reserve_s,
                             at=time.time()))
            os.makedirs(os.path.dirname(self.state_path) or ".",
                        exist_ok=True)
            with open(self.state_path, "w") as f:
                json.dump(stato, f, indent=1)


def parse_quota_error(testo: str) -> dict | None:
    """'Try again in 3:12:07' -> secondi al reset. None se non e' quota."""
    if not re.search(r"quota|runs limit|rate limit", testo or "", re.I):
        return None
    m = re.search(r"(\d{1,2}):(\d{2}):(\d{2})", testo or "")
    reset = (int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])) if m else None
    return dict(quota_esaurita=True, reset_in_s=reset,
                regola="niente retry: aspettare il reset o fallback senza "
                       "quota ZeroGPU")


def prompt_finale(prompt: str, trigger: str = "") -> str:
    parti = [p for p in (trigger, prompt.strip(), VINCOLI) if p]
    return ", ".join(parti)


def payload_klein(prompt: str, refs: list, width=576, height=1024,
                  seed=42, trigger="") -> dict:
    """Input posizionali endpoint 'infer', identici a hf-motion.mjs."""
    return dict(
        nodo="hf-zerogpu-klein4b", endpoint="infer",
        data=[prompt_finale(prompt, trigger),
              [{"image": r, "caption": None} for r in refs],
              "Distilled (4 steps)", seed, False,
              width, height, 4, 1, False],
        negative=NEGATIVE,
        nota="refs = file Gradio gia' caricati sullo Space (upload prima)")


def payload_zimage(prompt: str, width=576, height=1024, seed=42,
                   trigger="") -> dict:
    return dict(
        nodo="hf-zerogpu-zimage-turbo", endpoint=None,
        data=dict(prompt=prompt_finale(prompt, trigger), width=width,
                  height=height, num_inference_steps=9, guidance_scale=0.0,
                  seed=seed),
        negative=NEGATIVE,
        nota="schema logico: mappare sugli input reali letti da /config "
             "dello Space prima della chiamata, mai indovinare")


def pianifica(prompt: str, refs: list | None = None, trigger: str = "",
              identity_critical: bool = True, quota_seconds_left=None,
              quota_reset_in_s=None, lora_ready: bool = False,
              kaggle_ready: bool = False, allow_horde: bool = True,
              width: int = 576, height: int = 1024, seed: int = 42,
              execute: bool = False, uso: str = "commerciale",
              audit_ledger=None) -> dict:
    """Sceglie il nodo immagine o spiega perche' nessuno puo' partire ora.

    execute=False (default) = dry-run: piano completo, zero rete, zero
    quota. execute=True non esegue da solo: autorizza il chiamante a
    usare genera_klein() solo se il piano dice eseguibile=True.
    """
    refs = refs or []
    guard = QuotaGuard(seconds_left=quota_seconds_left,
                       reset_in_s=quota_reset_in_s)
    # I nodi bloccati per licenza/spesa si dichiarano sempre, anche se un
    # fallback precedente viene scelto: il piano deve mostrare perche'
    # Inference API e procedurale non sono opzioni.
    scartati = [dict(nodo=n["id"], motivo=n["nota"]) for n in NODI
                if n.get("bloccato_zero_spese") or n.get("solo_layout")]
    for nodo in NODI:
        nid = nodo["id"]
        # Guard audit unico: Kaggle solo test-interno, sconosciuti no.
        gate = autorizza_chiamata(nid, uso=uso, quantita=None)
        if not gate["ok"] and not (nodo.get("bloccato_zero_spese")
                                   or nodo.get("solo_layout")):
            scartati.append(dict(nodo=nid,
                                 motivo=f"guard audit: {gate['motivo']}"))
            continue
        if nodo.get("bloccato_zero_spese") or nodo.get("solo_layout"):
            continue  # gia' dichiarati in testa agli scartati
        if identity_critical and not nodo["reference"] and not (
                nid == "ai-horde-zimage" and not refs):
            scartati.append(dict(
                nodo=nid, motivo="identita' critica ma nodo senza "
                                 "reference/LoRA: personaggio a rischio"))
            continue
        if refs and not nodo["reference"]:
            scartati.append(dict(
                nodo=nid, motivo="reference fornite ma nodo testo-solo: "
                                 "le reference andrebbero perse"))
            continue
        if nid == "kaggle-klein4b-lora" and not (lora_ready
                                                 and kaggle_ready):
            scartati.append(dict(
                nodo=nid, motivo="LoRA non ancora allenato e/o account "
                                 "Kaggle troppo nuovo: pacchetto pronto "
                                 "in lora_identity_pack_25d, training no"))
            continue
        if nid == "ai-horde-zimage" and not allow_horde:
            scartati.append(dict(nodo=nid, motivo="Horde disattivato "
                                                  "dal chiamante"))
            continue
        if nid == "local-cpu-klein4b":
            # Ultimo fallback vero: sempre disponibile ma lento. Viene
            # scelto solo se nessun nodo GPU e' passato prima.
            payload = dict(nodo=nid, comando="python3 studio/draw.py "
                           "<model_folder> <job_folder>",
                           nota=nodo["nota"])
            return _piano(nodo, payload, scartati, execute,
                          eseguibile=True, guard=guard)
        ok, motivo = guard.puo_spendere(nodo["quota_reserve_s"])
        if not ok:
            scartati.append(dict(nodo=nid, motivo=motivo))
            continue
        if nodo.get("schema_da_verificare"):
            # Piano valido, esecuzione no: prima /config, poi si mappa.
            payload = payload_zimage(prompt, width, height, seed, trigger)
            piano = _piano(nodo, payload, scartati, execute,
                           eseguibile=False, guard=guard)
            piano["avviso"] = ("schema Space da verificare da /config "
                               "prima dell'esecuzione: piano dry-run "
                               "pronto, nessuna quota spesa")
            return piano
        payload = (payload_klein(prompt, refs, width, height, seed, trigger)
                   if nid == "hf-zerogpu-klein4b"
                   else payload_zimage(prompt, width, height, seed, trigger))
        if execute:
            # Riserva pool ZeroGPU condiviso PRIMA della chiamata reale.
            gate = autorizza_chiamata(
                nid, uso=uso, quantita=nodo["quota_reserve_s"],
                ledger=audit_ledger if audit_ledger is not None
                else LedgerQuote())
            if not gate["ok"]:
                scartati.append(dict(nodo=nid,
                                     motivo=f"guard audit: {gate['motivo']}"))
                continue
        return _piano(nodo, payload, scartati, execute,
                      eseguibile=True, guard=guard)
    return dict(nodo=None, eseguibile=False, esecuzione=False,
                dry_run=not execute, scartati=scartati,
                avviso="nessun nodo immagine eseguibile ora: dry-run "
                       "preparato, aspettare reset quota ZeroGPU o "
                       "usare il fallback CPU locale; mai servizi a "
                       "pagamento, mai modelli bloccati per licenza")


def _piano(nodo, payload, scartati, execute, eseguibile, guard):
    return dict(
        nodo=nodo["id"], modello=nodo["modello"],
        licenza=(MODELLI[nodo["modello"]]["licenza"]
                 if nodo["modello"] in MODELLI else None),
        space=nodo["space"], host=nodo["host"],
        quota_reserve_s=nodo["quota_reserve_s"],
        quota_seconds_left=guard.seconds_left,
        payload=payload, scartati=scartati,
        eseguibile=eseguibile,
        esecuzione=False,  # pianifica() non chiama mai rete
        dry_run=not execute,
        avviso=("dry-run: nessuna chiamata, nessuna quota spesa"
                if not execute else
                "esecuzione autorizzata dal chiamante: usare "
                "genera_klein() col guard, un tentativo solo"))


def genera_klein(prompt: str, ref_paths: list, out_path: str,
                 guard: QuotaGuard, width=576, height=1024, seed=42,
                 trigger="", token=None, session=None,
                 timeout_s=180) -> dict:
    """Chiamata reale allo Space klein ufficiale. Un tentativo, niente retry.

    Richiede token HF (env HF_TOKEN o argomento dal secret store, mai
    loggato) e guard con quota sufficiente. Su errore quota solleva con
    reset parsato: il chiamante passa al fallback, non riprova.
    """
    nodo = NODI[0]
    ok, motivo = guard.puo_spendere(nodo["quota_reserve_s"])
    if not ok:
        raise RuntimeError(f"guard quota: {motivo}")
    token = token or os.environ.get("HF_TOKEN")
    if not token and session is None:
        raise RuntimeError("HF_TOKEN assente: token solo da env/secret, "
                           "mai in chat; dalla VM Muse serve reconnect "
                           "con host klein o il secret del Worker")
    if session is None:
        import requests
        session = requests.Session()
    base = f"https://{nodo['host']}"
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    cfg = session.get(base + "/config", headers=headers, timeout=60)
    cfg.raise_for_status()
    api = cfg.json().get("api_prefix", "/gradio_api")
    fn = None
    for i, dep in enumerate(cfg.json().get("dependencies", [])):
        if dep.get("api_name") == nodo["endpoint"]:
            fn = dep.get("id", i)
    if fn is None:
        raise RuntimeError(f"endpoint {nodo['endpoint']} non trovato in "
                           f"/config dello Space: schema cambiato, stop")
    refs = []
    for path in ref_paths:
        with open(path, "rb") as f:
            up = session.post(base + api + "/upload", headers=headers,
                              files={"files": (os.path.basename(path), f)},
                              timeout=120)
        up.raise_for_status()
        refs.append({"path": up.json()[0],
                     "meta": {"_type": "gradio.FileData"}})
    payload = payload_klein(prompt, refs, width, height, seed, trigger)
    sess = f"aion{int(time.time() * 1000)}"
    join = session.post(base + api + "/queue/join", headers=headers,
                        json={"data": payload["data"], "fn_index": fn,
                              "event_data": None, "trigger_id": None,
                              "session_hash": sess}, timeout=60)
    join.raise_for_status()
    guard.registra(nodo["quota_reserve_s"], nodo["id"])
    deadline = time.time() + timeout_s
    with session.get(base + api + "/queue/data",
                     params={"session_hash": sess}, headers=headers,
                     stream=True, timeout=timeout_s) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if time.time() > deadline:
                raise RuntimeError("timeout Space klein: quota gia' "
                                   "riservata, niente retry automatico")
            if not line or not line.startswith("data:"):
                continue
            msg = json.loads(line[5:])
            if msg.get("msg") == "unexpected_error":
                testo = str(msg.get("message", ""))[:600]
                quota = parse_quota_error(testo)
                raise RuntimeError(f"Space klein errore: {testo} "
                                   f"quota={quota}")
            if msg.get("msg") == "process_completed":
                if not msg.get("success"):
                    testo = str(msg.get("output"))[:600]
                    raise RuntimeError(f"Space klein fallito: {testo} "
                                       f"quota={parse_quota_error(testo)}")
                out = msg["output"]["data"][0]
                if isinstance(out, list):
                    out = out[0]
                url = out.get("url") or (base + api + "/file="
                                         + out["path"])
                dl = session.get(url, timeout=120)
                dl.raise_for_status()
                if len(dl.content) < 5000:
                    raise RuntimeError(f"download troppo piccolo "
                                       f"({len(dl.content)}B): non e' "
                                       f"un'immagine")
                with open(out_path, "wb") as f:
                    f.write(dl.content)
                return dict(nodo=nodo["id"], file=out_path,
                            bytes=len(dl.content), seed=seed,
                            quota_reserve_s=nodo["quota_reserve_s"])
    raise RuntimeError("stream Space klein chiuso senza risultato")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "licenze":
        print(json.dumps(dict(modelli=MODELLI, bloccati=BLOCCATI),
                         indent=1, ensure_ascii=False))
        return 0
    quota = None
    if "--quota-secondi" in argv:
        i = argv.index("--quota-secondi")
        quota = float(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    prompt = " ".join(argv) or ("aion_astronaut and aion_hamster "
                                "teleport arrival, absurd planet")
    piano = pianifica(prompt, refs=["ref-astronauta.png"],
                      trigger="aion_astronaut",
                      quota_seconds_left=quota)
    print(json.dumps(piano, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
