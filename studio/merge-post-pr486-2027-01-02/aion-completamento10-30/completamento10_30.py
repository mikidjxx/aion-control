"""Completamento10-30 AION: ottimizzazione verso qualita' >=64/100.
Modulo originale sola stdlib. Ordina il completamento dei moduli esistenti
(fusione prima, colli di bottiglia forme/ambienti/acting) finche' il livello
proiettato raggiunge almeno 64. Proiezione dichiarata: la barra reale sale
solo con proof fusa che passa il gate Monitor.
"""
import hashlib, json

ASSI = {"forme":45,"ambienti":48,"acting":52,"movimenti":58,"shader":62,"colori":74,"suoni_vfx":55}
PESI = {"forme":20,"ambienti":16,"acting":18,"movimenti":14,"shader":12,"colori":10,"suoni_vfx":10}  # somma 100
TARGET = 64.0
RAM_MAX = 5200
VIETATE = ("carta","spesa","youtube_diretto","everx","minimax","hunyuan","kaggle_pubblicabile")

# interventi di completamento: guadagni attesi per asse (punti), costo min, RAM MB, pesante
INTERVENTI = [
 dict(id="fusione-proof-unica", guadagni={"forme":4,"ambienti":5,"acting":4,"movimenti":3,"shader":3,"suoni_vfx":4}, minuti=90, ram=4200, pesante=True, dipende=[]),
 dict(id="sculpt-teste-mani-strand", guadagni={"forme":9,"acting":3}, minuti=120, ram=4800, pesante=True, dipende=["fusione-proof-unica"]),
 dict(id="acting-shapekey-bocca", guadagni={"acting":9,"forme":2}, minuti=80, ram=3600, pesante=True, dipende=["sculpt-teste-mani-strand"]),
 dict(id="ambienti-profondita-1z", guadagni={"ambienti":10,"shader":2}, minuti=70, ram=3400, pesante=False, dipende=["fusione-proof-unica"]),
 dict(id="pbr-texture-in-scena", guadagni={"shader":7,"forme":2,"colori":2}, minuti=60, ram=3000, pesante=False, dipende=["fusione-proof-unica"]),
 dict(id="ik-fisica-cloth-rig", guadagni={"movimenti":8,"acting":2}, minuti=65, ram=3200, pesante=False, dipende=["fusione-proof-unica"]),
 dict(id="camera-inquadrature", guadagni={"acting":3,"ambienti":3,"movimenti":2}, minuti=40, ram=1800, pesante=False, dipende=[]),
 dict(id="particelle-fog-ssr-depth", guadagni={"suoni_vfx":6,"shader":3,"ambienti":2}, minuti=55, ram=2800, pesante=False, dipende=["ambienti-profondita-1z"]),
 dict(id="audio-sync-14lufs", guadagni={"suoni_vfx":7}, minuti=30, ram=1200, pesante=False, dipende=[]),
 dict(id="post-64-strati-lut", guadagni={"colori":3,"shader":3}, minuti=35, ram=1600, pesante=False, dipende=["pbr-texture-in-scena"]),
 dict(id="palette-colori-scena", guadagni={"colori":3,"ambienti":1}, minuti=25, ram=900, pesante=False, dipende=[]),
 dict(id="gate-monitor-barra", guadagni={}, minuti=20, ram=800, pesante=False, dipende=["fusione-proof-unica"]),
]

def livello(assi):
    return round(sum(assi[a]*PESI[a] for a in assi)/100.0, 2)

def pianifica(interventi=INTERVENTI, target=TARGET):
    assi = dict(ASSI); scelti=[]; fatti=set(); bloccate=[]
    pool=[dict(i) for i in interventi]
    # dedup fingerprint
    visti=set(); unici=[]
    for i in pool:
        fp=hashlib.sha256(i["id"].encode()).hexdigest()[:12]
        if fp in visti: continue
        visti.add(fp); unici.append(i)
    while livello(assi) < target:
        candidati=[i for i in unici if i["id"] not in fatti and all(d in fatti for d in i["dipende"])
                   and not any(v in i["id"] for v in VIETATE)]
        if not candidati: break
        # percorso critico prima: fusione -> sculpt -> acting -> ambienti (colli di bottiglia)
        critico=["fusione-proof-unica","sculpt-teste-mani-strand","acting-shapekey-bocca","ambienti-profondita-1z"]
        pronti=[i for i in candidati if i["id"] in critico]
        if pronti:
            best=min(pronti, key=lambda i: critico.index(i["id"]))
        else:
            def valore(i):
                # guadagno pesato sul gap: assi deboli valgono di piu'
                guad=sum(min(g,85-assi[a])*PESI[a]*(85-assi[a])/40.0 for a,g in i["guadagni"].items())/100.0
                return guad/max(i["minuti"],1)
            best=max(candidati, key=valore)
        for a,g in best["guadagni"].items(): assi[a]=min(95, assi[a]+g)
        scelti.append(best); fatti.add(best["id"])
    # onde anti-contesa: max 1 pesante, RAM<=5200, dipendenze in onde precedenti
    onde=[]; onda=[]; ram=0; pesanti=0; onda_di={}
    for i in scelti:
        min_onda=max([onda_di[d]+1 for d in i["dipende"] if d in onda_di], default=0)
        while len(onde)<=min_onda: onde.append([])
        k=min_onda
        while True:
            while len(onde)<=k: onde.append([])
            o=onde[k]
            if sum(x["ram"] for x in o)+i["ram"]<=RAM_MAX and sum(x["pesante"] for x in o)+(1 if i["pesante"] else 0)<=1:
                o.append(i); onda_di[i["id"]]=k; break
            k+=1
    onde=[o for o in onde if o]
    return dict(livello_iniziale=livello(ASSI), livello_proiettato=livello(assi), target=target,
                raggiunto=livello(assi)>=target, assi_iniziali=dict(ASSI), assi_proiettati=assi,
                scelti=[i["id"] for i in scelti], onde=[[i["id"] for i in o] for o in onde],
                minuti_totali=sum(i["minuti"] for i in scelti),
                ram_max_onda=max((sum(x["ram"] for x in o) for o in onde), default=0),
                pesanti_max_onda=max((sum(x["pesante"] for x in o) for o in onde), default=0))

if __name__=="__main__":
    print(json.dumps(pianifica(), indent=2, ensure_ascii=False))
