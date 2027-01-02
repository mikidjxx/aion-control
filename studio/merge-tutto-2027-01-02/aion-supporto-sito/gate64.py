import json, os
from PIL import Image, ImageDraw
# 64 controlli precisione sito: 8 campi x 8 check. Stato da revisioni Sito1-4 (2027-01-02) + live title check.
# P=pass F=fail U=non verificato (click login)
fields={
 "Navigazione":["PPPPPPFF","22 pagine/router hash ok; #music #raptor rotti"],
 "Pubblica":["PPPPFFFF","handler/guard/Accodamento ok; caption persa, click morti, Rifiuta=link"],
 "Import/Upload":["PPPPFFPU","chunked resume ok; no pre-check dimensione/tipo"],
 "Flow":["PPPPPPPU","#flow live prompt/keyframe/QA; generazione manuale"],
 "Libreria":["PPPPPFPU","tab/filtri/ricerca ok; packageText senza guard"],
 "Mobile/Design":["PPPPFFFF","cartoon/chiarezza ok; touch 35px, testi 11px, contrasto viola, 1.4MB"],
 "Backend/Sicurezza":["PPFFFFFF","auth fail-closed ok; log URL firmati, no rate-limit, SSRF import, CSP inline"],
 "Prestazioni":["PPPPFFFF","0 errori Worker; wall p99 3.36s, index 1.4MB, schema ogni req, 5 cron"],
}
rows=[]; tot={"P":0,"F":0,"U":0}
for name,(code,note) in fields.items():
    assert len(code)==8, name
    c={k:code.count(k) for k in tot}
    for k in tot: tot[k]+=c[k]
    rows.append({"campo":name,"check":code,**c,"score_pct":round(100*c["P"]/8,1),"nota":note})
score=round(100*tot["P"]/64,1)
gate={"agente":"SupportoSito","data":"2027-01-02","metodo":"64 check precisione (8 campi x 8), evidenze revisioni Sito1-4 + live title AION Studio crawl 04:49 UTC","totale":tot,"score_pct":score,"gate":"FAIL" if tot["F"] else "PASS","campi":rows,"fix_priorita":["route #music/#raptor","salvare caption Pubblica","handler prima guard dati","touch>=44px testi>=12.5px contrasto viola AA","redact_query_string + rate limit + cap import URL","ridurre index 1.4MB data-URI"],"zero_spend":True,"merge":False}
d=os.path.expanduser("~/workspace/your_files/aion-supporto-sito")
json.dump(gate,open(d+"/gate.json","w"),ensure_ascii=False,indent=2)
# prima/dopo: prima=7 strati generici, dopo=64 check precisi
img=Image.new("RGB",(1080,1350),(18,16,48)); dr=ImageDraw.Draw(img)
dr.text((40,30),"SUPPORTO SITO - PRECISIONE 64 CHECK",fill=(255,210,60))
dr.text((40,70),f"Prima: 7 controlli generici   Dopo: 64 check  Score {score}%  PASS {tot['P']} FAIL {tot['F']} NV {tot['U']}",fill=(255,255,255))
y=130
for r in rows:
    dr.text((40,y),f"{r['campo']}",fill=(255,255,255)); y+=28
    x=40
    for ch in r["check"]:
        col={"P":(60,220,120),"F":(255,80,80),"U":(255,190,60)}[ch]
        dr.rectangle([x,y,x+52,y+34],fill=col); dr.text((x+20,y+10),ch,fill=(0,0,0)); x+=60
    dr.text((540,y+8),f"{r['score_pct']}%",fill=(255,210,60)); y+=58
    dr.text((40,y),r["nota"][:95],fill=(190,190,220)); y+=52
dr.text((40,y+10),"Gate FAIL onesto: fix sopra prima di presentare come salto.",fill=(255,120,120))
img.save(d+"/prima-dopo-64check.png")
with open(d+"/report.md","w") as f:
    f.write(f"# SupportoSito — precisione 64 check\n\nScore **{score}%** PASS {tot['P']}/64 FAIL {tot['F']} non verificati {tot['U']} (click dietro login). Gate **FAIL** onesto, zero spend, nessun merge.\n\n")
    for r in rows: f.write(f"- **{r['campo']}** {r['check']} {r['score_pct']}% — {r['nota']}\n")
    f.write("\nFix priorità:\n"+"\n".join(f"1. {x}" for x in gate["fix_priorita"])+"\n")
print(json.dumps({"score":score,**tot}))
