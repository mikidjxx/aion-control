"""CPU gratuite legali AION: routing render/encode/QA (2027-01-01).

Batch 3 aggiunzioni:
1 Kaggle CPU 4 core/30GB sessioni 12h (account familiari propri, sblocco in attesa)
2 GitHub Actions standard public repo SOLO produzione/test/deploy del progetto
3 Cloudflare Workers Free orchestrazione leggera 10ms CPU/richiesta

Altri nodi in ledger: Oracle ARM 2 OCPU/12GB sempre gratis ma carta signup,
HF Spaces CPU Basic 2vCPU/16GB ma creazione compute Space richiede PRO,
Google/AWS/Azure crediti+always-free serverless con carta, Render/Railway
piccoli/sleep, Fly trial, Deno in chiusura, Vercel Hobby non commerciale.
Mai mining, multi-account, circonvenzione, CI come render farm generica.
"""
from __future__ import annotations
import json, sys
try:
    from audit_fix_guard_25d import filtra_candidati, LedgerQuote
except Exception:  # pragma: no cover
    from studio.audit_fix_guard_25d import (  # type: ignore
        filtra_candidati, LedgerQuote)

CPU_PROVIDERS = {
 "kaggle-cpu": dict(cpu="4 core", ram="30GB", quota="sessioni max 12h; quota CPU settimanale non pubblicata",
  status="account-collegati-sblocco-in-attesa", card=False, automation="API kernel ufficiale",
  tasks=["encode", "qa", "render-cpu", "upscale-cpu"], commercial="verificare termini account; uso proprio",
  note="stessi account GPU familiari; account nuovi bloccati finora anche per notebook"),
 "github-actions": dict(cpu="standard Linux public 4vCPU/16GB (private 2/8)", ram="16GB public",
  quota="standard runner free/unlimited public repo; job max 6h; artifact 500MB Free",
  status="attivo-solo-ci-progetto", card=False, automation="workflow repo",
  tasks=["test", "qa-contatto", "encode-proof-ci", "deploy"],
  commercial="vietato uso unrelated/serverless/mining; solo produzione/test/deploy/pubblicazione progetto",
  note="NON render farm generale: cap prudente AION 2 job/giorno legati a commit/PR"),
 "cloudflare-workers": dict(cpu="10ms CPU/richiesta", ram="128MB isolate", quota="100k richieste/giorno",
  status="attivo", card=False, automation="Worker esistente",
  tasks=["routing", "metadata", "coda", "webhook"], commercial="ok nei limiti piano",
  note="orchestrazione, mai encode/render"),
 "oracle-arm": dict(cpu="2 OCPU Ampere A1", ram="12GB", quota="1500 OCPU-h + 9000 GB-h/mese, sempre gratis, home region",
  status="da-attivare-carta", card=True, automation="VM SSH/API runner AION",
  tasks=["encode", "qa", "render-cpu", "queue-runner"], commercial="ok termini OCI; idle reclaim 7 giorni",
  note="miglior CPU sempre accesa; signup richiede carta verifica, scelta Mirko"),
 "hf-spaces-cpu": dict(cpu="2 vCPU", ram="16GB", quota="CPU Basic free hardware, sleep inattivita",
  status="bloccato-creazione-pro", card=True, automation="Space Gradio/Docker",
  tasks=["qa-leggera"], commercial="creazione compute Space richiede PRO $9/mese: escluso zero-spese",
  note="ZeroGPU resta nodo GPU separato"),
 "google-cloud": dict(cpu="e2-micro 0.25 core condiviso / Cloud Run 180k vCPU-s mese", ram="1GB VM",
  quota="always-free mensile regioni US VM; $300/90 giorni trial", status="da-attivare-carta",
  card=True, automation="API/VM/Cloud Run", tasks=["encode-leggero", "qa"],
  commercial="billing account richiesto; EU VM non free", note="Cloud Run utile burst se Mirko sceglie carta"),
 "aws-azure": dict(cpu="Lambda/Functions 400k GB-s mese", ram="variabile",
  quota="crediti signup AWS fino $200/6 mesi, Azure $200/30 giorni + always-free funzioni",
  status="da-attivare-carta", card=True, automation="API serverless",
  tasks=["qa", "thumbnail", "encode-breve"], commercial="carta richiesta; timeout serverless",
  note="non server render continuo"),
 "render-railway-fly": dict(cpu="Render 0.1 CPU; Railway 1vCPU cap credito; Fly trial", ram="512MB",
  quota="Render 750h/mese sleep 15min; Railway $1/mese circa; Fly $1/7 giorni",
  status="da-attivare-debole", card=False, automation="container/API",
  tasks=["webhook", "qa-leggera"], commercial="verificare piano; troppo deboli encode",
  note="non contati capacita render"),
 "deno-vercel": dict(cpu="Deno 10h active CPU/mese; Vercel 4h", ram="serverless",
  quota="1M richieste/invocazioni mese", status="esclusi", card=False, automation="functions",
  tasks=["metadata"], commercial="Vercel Hobby personale non commerciale; Deno Deploy chiusura annunciata",
  note="non costruire pipeline AION commerciale sopra"),
 "interno-vm": dict(cpu="VM AION", ram="condivisa", quota="sempre disponibile",
  status="attivo", card=False, automation="piena", tasks=["encode", "qa", "render-cpu", "audio"],
  commercial="ok", note="fallback garantito"),
}

CHAINS = {
 "encode": ["kaggle-cpu", "oracle-arm", "interno-vm"],
 "qa": ["github-actions", "kaggle-cpu", "cloudflare-workers", "interno-vm"],
 "render-cpu": ["kaggle-cpu", "oracle-arm", "interno-vm"],
 "orchestrazione": ["cloudflare-workers", "interno-vm"],
}
ACTIVE = {"attivo", "attivo-solo-ci-progetto"}

def route(task: str, uso: str = "commerciale") -> dict:
    if task not in CHAINS: raise ValueError(f"task sconosciuto: {task}")
    skipped=[]
    # Guard audit unico prima di instradare: Kaggle solo test-interno,
    # Oracle mai (Mirko: evitiamo), sconosciuti bloccati.
    ammessi = set(filtra_candidati(CHAINS[task], uso=uso)["ammessi"])
    for pid in CHAINS[task]:
        if pid not in ammessi:
            skipped.append(dict(provider=pid, status="guard-audit",
                                note="bloccato da guard commerciale audit"))
            continue
        p=CPU_PROVIDERS[pid]
        if p["status"] in ACTIVE:
            return dict(task=task, provider=pid, cpu=p["cpu"], ram=p["ram"],
                        quota=p["quota"], status=p["status"], skipped=skipped,
                        guard="GitHub Actions solo CI progetto" if pid=="github-actions" else "zero spese")
        skipped.append(dict(provider=pid, status=p["status"], note=p["note"]))
    return dict(task=task, provider=None, skipped=skipped)

def totals() -> dict:
    return dict(
      batch3=["Kaggle CPU 4 core/30GB (sblocco attesa)",
              "GitHub Actions CI progetto public repo",
              "Cloudflare Workers orchestrazione 10ms"],
      strongest_if_card="Oracle ARM 2 OCPU/12GB sempre gratis, runner encode/QA 24/7",
      guaranteed_now="VM interna + Cloudflare orchestrazione + Actions CI; Kaggle CPU quando sbloccato",
      excluded="HF CPU Space PRO, Vercel Hobby commerciale, Deno chiusura, Render/Railway/Fly deboli/trial",
      verdict="CPU gratis vera: Kaggle per batch, Oracle per sempre acceso con carta, Actions solo test/QA progetto.")

def status() -> dict:
    return dict(providers=CPU_PROVIDERS, chains=CHAINS, totals=totals(),
                routes={t: route(t) for t in CHAINS})

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv)>1 else None
    print(json.dumps(route(arg) if arg in CHAINS else status(), indent=1, ensure_ascii=False))
