"""Ottimizzazione5-50 AION: allocatore greedy verso livello qualita' 66,4.

Principio Mirko 64 strati: ogni intervento e' scomposto in micro-strati e
valutato per guadagno pesato / costo, con rendimenti decrescenti, vincolo
1 job pesante alla volta (VM 4 vCPU / 7,8 GiB), RAM <= 5200 MB, dedup.
La proiezione NON e' una misura: il livello sale solo con gate Monitor reale
su proof fusa. Monitor film-3D resta FAIL finche' forme/acting < 85.
Zero spend, niente carta, YouTube diretto in pausa, EverX evitato.
"""
import hashlib, json

TARGET = 66.4
PESI = {"Forme/sculpt": .22, "Acting": .18, "Movimenti": .15,
        "Shader/materiali": .15, "Ambienti": .15, "Colori": .07, "Suoni/VFX": .08}
# Stato da aion-barra-crescita/gate.json (58,6 dichiarato; qui ricalcolato pesato)
ASSI = {"Forme/sculpt": 45, "Acting": 52, "Movimenti": 64,
        "Shader/materiali": 68, "Ambienti": 56, "Colori": 76, "Suoni/VFX": 62}

# nome, asse, delta pieno, cpu_min, ram_mb, pesante, prerequisiti
CANDIDATI = [
    ("sculpt teste/mani topologia pulita", "Forme/sculpt", 14, 180, 4200, True, []),
    ("shell fur/strand criniera+pelo", "Forme/sculpt", 8, 120, 3800, True, ["sculpt teste/mani topologia pulita"]),
    ("interno bocca/denti/occhio rosso", "Acting", 9, 90, 2600, True, ["sculpt teste/mani topologia pulita"]),
    ("shapekey brow/jaw + blink sync", "Acting", 8, 60, 1800, False, ["interno bocca/denti/occhio rosso"]),
    ("IK/cloth su GLB v004 in scena", "Movimenti", 7, 70, 2400, False, []),
    ("fisica peso/contatto + recoil", "Movimenti", 5, 50, 1600, False, ["IK/cloth su GLB v004 in scena"]),
    ("PBR/texture 64 strati su GLB", "Shader/materiali", 7, 80, 3000, True, []),
    ("emissive lava/oro/occhio beat", "Shader/materiali", 4, 30, 900, False, ["PBR/texture 64 strati su GLB"]),
    ("terrain/procedural arena Godot", "Ambienti", 10, 110, 3600, True, []),
    ("fog/SSR/volumetriche in scena", "Ambienti", 7, 65, 2200, False, ["terrain/procedural arena Godot"]),
    ("palette/LUT 64 micro-strati", "Colori", 4, 25, 700, False, []),
    ("particelle Effekseer-like + audio -14 LUFS", "Suoni/VFX", 9, 55, 1700, False, []),
    ("camera angolazioni/prospettive gate", "Ambienti", 4, 35, 1000, False, []),
    ("fusione proof unica + gate Monitor", "Acting", 3, 45, 2000, False,
     ["shapekey brow/jaw + blink sync", "fog/SSR/volumetriche in scena"]),
    ("Jolt-like rigid body detriti/impatti", "Movimenti", 4, 45, 1500, False, []),
    ("Recast-like folla pubblico navigazione", "Ambienti", 5, 50, 1800, False, []),
    ("Voxel distruttibile piattaforma", "Ambienti", 4, 60, 2400, False, []),
    ("retarget animazioni AAA + x-sheet", "Acting", 6, 55, 1600, False, []),
    ("LOD modelli 3D + Draco/meshopt", "Forme/sculpt", 5, 40, 1400, False, []),
    ("texture AAA tileable 64 strati", "Shader/materiali", 5, 45, 1900, False, []),
    ("governor motore cache/dirty-tile", "Movimenti", 3, 30, 900, False, []),
]

def livello(assi):
    return round(sum(assi[a] * PESI[a] for a in PESI), 2)

def ottimizza(budget_cpu=1500, ram_max=5200):
    assi, scelti, fatti, cpu = dict(ASSI), [], set(), 0
    visti = set()
    while livello(assi) < TARGET:
        migliore = None
        for nome, asse, delta, c, ram, pesante, pre in CANDIDATI:
            if nome in fatti or ram > ram_max or cpu + c > budget_cpu:
                continue
            if any(p not in fatti for p in pre):
                continue
            fp = hashlib.sha256(nome.encode()).hexdigest()[:12]
            if fp in visti:
                continue
            # rendimenti decrescenti: piu' l'asse e' alto, meno rende
            eff = delta * (100 - assi[asse]) / 100.0
            guadagno = eff * PESI[asse]
            score = guadagno / c * (0.85 if pesante else 1.0)
            if migliore is None or score > migliore[0]:
                migliore = (score, nome, asse, eff, c, ram, pesante, fp)
        if migliore is None:
            break
        _, nome, asse, eff, c, ram, pesante, fp = migliore
        assi[asse] = min(100, assi[asse] + eff)
        cpu += c; fatti.add(nome); visti.add(fp)
        scelti.append({"task": nome, "asse": asse, "delta_effettivo": round(eff, 2),
                       "cpu_min": c, "ram_mb": ram, "pesante": pesante,
                       "livello_dopo": livello(assi)})
    return {"livello_iniziale_pesato": livello(ASSI), "livello_dichiarato_barra": 58.6,
            "target": TARGET, "livello_proiettato": livello(assi),
            "assi_iniziali": ASSI, "assi_proiettati": {k: round(v, 1) for k, v in assi.items()},
            "task_scelti": scelti, "cpu_totale_min": cpu,
            "vincoli": {"max_job_pesanti_simultanei": 1, "ram_max_mb": ram_max,
                        "dedup_fingerprint": True, "strati": 64},
            "monitor_film3d": "FAIL (forme/acting < 85): proiezione, non misura",
            "pass": livello(assi) >= TARGET and all(t["ram_mb"] <= ram_max for t in scelti)}

if __name__ == "__main__":
    print(json.dumps(ottimizza(), indent=2, ensure_ascii=False))
