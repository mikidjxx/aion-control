#!/usr/bin/env python3
"""VerificaPreMerge5: audit deterministico pre-merge AION. Solo stdlib+Pillow opzionale."""
import json, os, re, time, hashlib
from pathlib import Path
ROOT=Path.home()/"workspace/your_files"; OUT=ROOT/"aion-verifica-premerge5"
SECRET=re.compile(r'(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|Bearer\s+[A-Za-z0-9._-]{24,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)')
def audit():
    dirs=sorted([p for p in ROOT.glob("aion-*") if p.is_dir() and p.name!="aion-verifica-premerge5"])
    complete=[]; incomplete=[]; invalid_json=[]; secrets=[]; missing={"gate":0,"report":0,"script":0,"prima_dopo":0}
    recent=[]
    now=time.time()
    for d in dirs:
        try: files=[f for f in d.iterdir() if f.is_file()]
        except OSError: continue
        names=[f.name.lower() for f in files]
        has={"gate":any(n.startswith("gate") and n.endswith(".json") for n in names),
             "report":any(n.startswith("report") and n.endswith(".md") for n in names),
             "script":any(n.endswith((".py",".js",".mjs",".c",".glsl",".wgsl")) for n in names),
             "prima_dopo":any("prima-dopo" in n and n.endswith(".png") for n in names)}
        for k,v in has.items():
            if not v: missing[k]+=1
        (complete if all(has.values()) else incomplete).append(d.name)
        if now-d.stat().st_mtime < 7200: recent.append(d.name)
        for f in files:
            try:
                if f.suffix==".json" and f.stat().st_size<2_000_000:
                    json.loads(f.read_text(errors="ignore"))
                if f.suffix in (".py",".md",".json",".js",".mjs",".txt") and f.stat().st_size<500_000:
                    if SECRET.search(f.read_text(errors="ignore")): secrets.append(f"{d.name}/{f.name}")
            except json.JSONDecodeError: invalid_json.append(f"{d.name}/{f.name}")
            except OSError: pass
    stems={}
    for d in dirs:
        s=re.sub(r'\d+$','',d.name); stems.setdefault(s,[]).append(d.name)
    dup_groups={k:v for k,v in stems.items() if len(v)>3}
    st=os.statvfs(ROOT); free_pct=100*st.f_bavail/st.f_blocks
    load=os.getloadavg()[0]
    blockers=[]
    if secrets: blockers.append(f"segreti potenziali in {len(secrets)} file: NON mergiare finche non verificati")
    if invalid_json: blockers.append(f"{len(invalid_json)} JSON invalidi da correggere/escludere")
    if incomplete: blockers.append(f"{len(incomplete)} consegne incomplete: mergiare solo complete o escluderle esplicitamente")
    if load>8: blockers.append(f"load VM {load:.1f} su 4 vCPU: test pesanti non affidabili, max 1 job pesante")
    result={"cartelle_agente":len(dirs),"complete_4su4":len(complete),"incomplete":len(incomplete),
      "completezza_pct":round(100*len(complete)/max(1,len(dirs)),1),"mancanti":missing,
      "json_invalidi":invalid_json[:50],"json_invalidi_totale":len(invalid_json),
      "file_con_potenziali_segreti":secrets[:50],"segreti_totale":len(secrets),
      "gruppi_stem_grandi":len(dup_groups),"recenti_2h":len(recent),
      "disco_libero_pct":round(free_pct,1),"load_vm":round(load,2),
      "blockers":blockers,
      "verdetto_merge":"BLOCCATO finche blockers non risolti/esclusi; approvazione Mirko sempre richiesta" if blockers else "PRONTO per approvazione Mirko",
      "regole":["niente carta/spesa","YouTube diretto in pausa","EverX evitato","MiniMax/Hunyuan UE vietati","Kaggle mai pubblicabile","binari/vendor fuori repo","merge raggruppato ~5 task"]}
    stable={k:v for k,v in result.items() if k not in ("load_vm","disco_libero_pct","blockers","verdetto_merge")}
    result["hash_piano"]=hashlib.sha256(json.dumps(stable,sort_keys=True).encode()).hexdigest()[:16]
    return result
if __name__=="__main__":
    r=audit(); OUT.mkdir(exist_ok=True)
    (OUT/"gate.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print(json.dumps(r,indent=2,ensure_ascii=False))
