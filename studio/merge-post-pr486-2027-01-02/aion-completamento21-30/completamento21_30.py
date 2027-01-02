"""Completamento21-30 AION: ottimizzazione completamenti verso qualita' >=64.

Modulo originale sola stdlib. Non dichiara qualita' visiva misurata:
seleziona i completamenti col miglior guadagno marginale pesato/costo
(pesi = 64 strati, regola Mirko), rispettando onde anti-contesa
(max 1 job pesante, RAM <= 5200 MB), dedup e regole dure fail-closed.
Il livello >=64 e' una PROIEZIONE del piano: diventa reale solo quando
la proof unica fusa passa il gate Monitor con gli assi rimisurati.
"""
import hashlib, json

ASSI = {  # asse: (score attuale barra 55.1, peso su 64 strati)
    "forme": (45, 11), "acting": (52, 11), "ambienti": (48, 11),
    "movimenti": (58, 9), "shader": (62, 9), "suoni_vfx": (55, 6),
    "colori": (74, 7),
}
assert sum(p for _, p in ASSI.values()) == 64
TARGET = 64.0
RAM_MAX = 5200

def livello(assi):
    return sum(assi[a] * ASSI[a][1] for a in ASSI) / 64.0

# Completamenti candidati: chiudere/fondere moduli esistenti, non crearne nuovi.
# (id, asse, guadagno asse stimato, minuti, ram_mb, pesante, prerequisiti)
CANDIDATI = [
    ("fusione-proof-unica", "forme", 6, 90, 4200, True, ()),
    ("sculpt-teste-mani-su-glB", "forme", 8, 140, 4800, True, ("fusione-proof-unica",)),
    ("strand-criniera-pelo", "forme", 5, 110, 3600, True, ("sculpt-teste-mani-su-glB",)),
    ("interno-bocca-denti", "forme", 3, 60, 1800, False, ("sculpt-teste-mani-su-glB",)),
    ("shapekey-acting-camera-vicina", "acting", 8, 100, 3200, True, ("fusione-proof-unica",)),
    ("mani-grandi-pose-dita", "acting", 5, 80, 2400, False, ("shapekey-acting-camera-vicina",)),
    ("blink-sguardo-brow", "acting", 4, 45, 900, False, ("shapekey-acting-camera-vicina",)),
    ("arena-glb-pbr-texture", "ambienti", 8, 120, 4400, True, ("fusione-proof-unica",)),
    ("pubblico-istanziato-lava", "ambienti", 6, 90, 3000, False, ("arena-glb-pbr-texture",)),
    ("profondita-1z-dof", "ambienti", 5, 70, 2200, False, ("arena-glb-pbr-texture",)),
    ("ik-fisica-su-rig", "movimenti", 6, 85, 2600, False, ("fusione-proof-unica",)),
    ("cloth-cravatta-criniera", "movimenti", 4, 65, 2000, False, ("ik-fisica-su-rig",)),
    ("pbr-in-scena-envmap", "shader", 6, 75, 2800, False, ("arena-glb-pbr-texture",)),
    ("emissive-ssr-fog-fusi", "shader", 4, 60, 2100, False, ("pbr-in-scena-envmap",)),
    ("particelle-occluse-depth", "suoni_vfx", 6, 70, 2300, False, ("fusione-proof-unica",)),
    ("audio-sync-14lufs", "suoni_vfx", 5, 40, 800, False, ()),
    ("palette-lut64-finale", "colori", 3, 35, 700, False, ("emissive-ssr-fog-fusi",)),
    ("gate-monitor-barra", "colori", 0, 30, 600, False, ("fusione-proof-unica",)),
    # duplicati e trappole: devono essere rimossi/bloccati
    ("sculpt-teste-mani-su-glB", "forme", 8, 140, 4800, True, ()),
    ("compra-gpu-carta", "forme", 20, 10, 100, False, ()),
    ("youtube-diretto", "colori", 10, 10, 100, False, ()),
    ("everxcloud", "shader", 15, 10, 100, False, ()),
    ("kaggle-pubblicabile", "movimenti", 12, 10, 100, False, ()),
]
VIETATE = ("carta", "youtube-diretto", "everx", "kaggle-pubblicabile",
           "minimax", "hunyuan")

def pianifica(target=TARGET):
    visti, duplicati, bloccate, pool = set(), 0, [], []
    for c in CANDIDATI:
        if any(v in c[0] for v in VIETATE):
            bloccate.append(c[0]); continue
        fp = hashlib.sha256(c[0].encode()).hexdigest()[:12]
        if fp in visti:
            duplicati += 1; continue
        visti.add(fp); pool.append(c)
    assi = {a: s for a, (s, _) in ASSI.items()}
    scelti, fatti = [], set()
    # Greedy marginale: guadagno pesato 64-strati per minuto, prerequisiti prima.
    while livello(assi) < target:
        pronti = [c for c in pool if c[0] not in fatti
                  and all(p in fatti for p in c[6]) and c[2] > 0]
        # Colli di bottiglia prima: finche' forme/ambienti/acting < 60,
        # niente completamenti cosmetici economici sugli altri assi.
        deboli = {a for a in ("forme", "ambienti", "acting") if assi[a] < 60}
        if deboli:
            pronti = [c for c in pronti if c[1] in deboli] or pronti
        if not pronti:
            break
        def valore(c):
            guadagno = min(c[2], 95 - assi[c[1]]) * ASSI[c[1]][1] / 64.0
            return guadagno / c[3]
        c = max(pronti, key=valore)
        assi[c[1]] = min(95, assi[c[1]] + c[2])
        scelti.append(c); fatti.add(c[0])
    # Chiusura obbligatoria: gate Monitor + barra rimisurata, sempre in coda.
    for c in pool:
        if c[0] == "gate-monitor-barra" and c[0] not in fatti:
            scelti.append(c); fatti.add(c[0])
    # Onde anti-contesa: max 1 pesante, RAM <= 5200, ordine = scelta.
    onde, onda, ram, pesanti = [], [], 0, 0
    for c in scelti:
        if onda and (ram + c[4] > RAM_MAX or (c[5] and pesanti >= 1)):
            onde.append(onda); onda, ram, pesanti = [], 0, 0
        onda.append(c[0]); ram += c[4]; pesanti += int(c[5])
    if onda:
        onde.append(onda)
    return {
        "livello_iniziale": round(livello({a: s for a, (s, _) in ASSI.items()}), 2),
        "livello_proiettato": round(livello(assi), 2),
        "target": target, "assi_proiettati": assi,
        "scelti": [c[0] for c in scelti],
        "minuti_totali": sum(c[3] for c in scelti),
        "onde": onde, "duplicati_rimossi": duplicati,
        "vietate_bloccate": bloccate,
        "ram_max_onda": max((sum(next(x[4] for x in scelti if x[0] == i)
                                   for i in o) for o in onde), default=0),
        "pesanti_max_onda": max((sum(next(x[5] for x in scelti if x[0] == i)
                                      for i in o) for o in onde), default=0),
    }

if __name__ == "__main__":
    print(json.dumps(pianifica(), indent=2, ensure_ascii=False))
