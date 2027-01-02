#!/usr/bin/env python3
"""Completamento23-30 AION: ottimizzazione completamento fino a qualita' >= 64.

Modulo originale sola stdlib. Parte dagli assi correnti della barra crescita
(script aggiornato, non il gate.json fermo a 55.1) e sceglie con ricerca
esatta il sottoinsieme di interventi gia' preparati dai moduli AION
(fisica/IK/cloth/PBR/texture/shader/particelle/fog/SSR/post/emissive e
operatori AAA Jolt/Terrain3D/Effekseer/Voxel/Recast) che porta il livello
pesato proiettato ad almeno 64 al costo minimo, con soglie minime sugli
assi deboli per non barare alzando solo colori/post.

Onesta': 64 e' livello PROIETTATO del piano. Il livello vero sale solo
quando la proof unica fusa viene ri-punteggiata dal Monitor Qualita';
monitor film-3D resta FAIL finche' forme/acting < 85.
Regole dure fail-closed: niente carta/spesa, YouTube diretto in pausa,
EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
"""
from itertools import combinations
from pathlib import Path

# Assi correnti da aion-barra-crescita/barra_crescita.py (score Monitor)
ASSI = [
    ("Forme / sculpt", 45, 20),
    ("Acting facce/mani", 52, 20),
    ("Movimenti / peso", 64, 15),
    ("Shader / materiali", 68, 15),
    ("Ambienti / profondita'", 56, 10),
    ("Colori", 76, 10),
    ("Suoni / VFX", 62, 10),
]
OBIETTIVO = 64.0
# Soglie minime anti-gaming sugli assi deboli (colli di bottiglia)
SOGLIE_MIN = {"Forme / sculpt": 60, "Acting facce/mani": 63,
              "Ambienti / profondita'": 66}

# Interventi di completamento: moduli gia' consegnati da fondere in scena/proof
# (nome, guadagni per asse, costo minuti stimati VM, onda)
INTERVENTI = [
    ("Sculpt teste/mani + strand su GLB v004",
     {"Forme / sculpt": 14, "Acting facce/mani": 6}, 180, 1),
    ("Shapekey acting + camera vicina picchi",
     {"Acting facce/mani": 13, "Forme / sculpt": 3}, 120, 1),
    ("Terrain3D + procedural geometry in scena arena",
     {"Ambienti / profondita'": 16, "Shader / materiali": 4}, 140, 2),
    ("Texture PBR + materiali in scena (non lookdev sfere)",
     {"Shader / materiali": 10, "Forme / sculpt": 4}, 90, 2),
    ("Fusione fisica + IK + cloth sul rig",
     {"Movimenti / peso": 10, "Acting facce/mani": 4}, 100, 2),
    ("Fusione particelle/emissive/fog/SSR/post64",
     {"Suoni / VFX": 12, "Shader / materiali": 5, "Colori": 3}, 110, 3),
    ("Palette colori + grade 64 strati",
     {"Colori": 6, "Shader / materiali": 2}, 40, 3),
    ("Angolazioni/inquadrature/prospettive camera",
     {"Ambienti / profondita'": 6, "Movimenti / peso": 5,
      "Acting facce/mani": 3}, 70, 3),
    ("Recast Navigation pubblico/folla arena",
     {"Ambienti / profondita'": 7, "Movimenti / peso": 4}, 80, 3),
    ("Voxel Tools distruzione/debris arena",
     {"Ambienti / profondita'": 8, "Suoni / VFX": 5}, 90, 3),
    ("Effekseer VFX poteri in scena",
     {"Suoni / VFX": 10, "Colori": 3}, 70, 3),
    ("Jolt Physics ragdoll/recoil KO",
     {"Movimenti / peso": 8, "Forme / sculpt": 2}, 90, 2),
]

VIETATE = ("carta", "spesa", "youtube diretto", "everx", "minimax",
           "hunyuan", "kaggle pubblicabile")


def livello(assi):
    return round(sum(s * w for _, s, w in assi) / sum(w for _, _, w in assi), 2)


def applica(scelti):
    punteggi = {n: s for n, s, _ in ASSI}
    for nome in scelti:
        guadagni = next(g for n, g, _, _ in INTERVENTI if n == nome)
        for asse, delta in guadagni.items():
            punteggi[asse] = min(100, punteggi[asse] + delta)
    return [(n, punteggi[n], w) for n, _, w in ASSI]


def ottimizza(obiettivo=OBIETTIVO):
    """Ricerca esatta: costo minimo con livello >= obiettivo e soglie deboli."""
    nomi = [n for n, _, _, _ in INTERVENTI]
    costi = {n: c for n, _, c, _ in INTERVENTI}
    migliore = None
    for r in range(len(nomi) + 1):
        for combo in combinations(nomi, r):
            assi = applica(combo)
            liv = livello(assi)
            if liv < obiettivo:
                continue
            if any(dict((n, s) for n, s, _ in assi)[a] < soglia
                   for a, soglia in SOGLIE_MIN.items()):
                continue
            costo = sum(costi[n] for n in combo)
            chiave = (costo, len(combo), combo)
            if migliore is None or chiave < migliore[0]:
                migliore = (chiave, combo, assi, liv)
    if migliore is None:
        raise ValueError("nessun piano raggiunge l'obiettivo")
    _, combo, assi, liv = migliore
    onde = {}
    for nome in combo:
        onda = next(o for n, _, _, o in INTERVENTI if n == nome)
        onde.setdefault(onda, []).append(nome)
    return {"scelti": list(combo), "costo_minuti": sum(costi[n] for n in combo),
            "assi_proiettati": {n: s for n, s, _ in assi},
            "livello_proiettato": liv,
            "onde": {str(k): v for k, v in sorted(onde.items())}}


def audit_completezza(root=None):
    """Audit reale cartelle agente: complete 4/4 vs incomplete da completare."""
    root = root or (Path.home() / "workspace/your_files")
    cartelle = sorted(p for p in root.glob("aion-*") if p.is_dir())
    complete, incomplete = [], []
    for p in cartelle:
        nomi = [f.name.lower() for f in p.iterdir() if f.is_file()]
        pezzi = {
            "gate": any(n.startswith("gate") and n.endswith(".json") for n in nomi),
            "report": any(n.startswith("report") and n.endswith(".md") for n in nomi),
            "script": any(n.endswith(".py") for n in nomi),
            "prima_dopo": any("prima-dopo" in n and n.endswith(".png") for n in nomi),
        }
        (complete if all(pezzi.values()) else incomplete).append(
            p.name if all(pezzi.values()) else
            {"cartella": p.name,
             "manca": [k for k, v in pezzi.items() if not v]})
    return {"cartelle_totali": len(cartelle), "complete": len(complete),
            "incomplete": len(incomplete),
            "incomplete_dettaglio": incomplete[:40]}


if __name__ == "__main__":
    piano = ottimizza()
    print("livello ora", livello(ASSI), "-> proiettato",
          piano["livello_proiettato"], "costo", piano["costo_minuti"], "min")
    for nome in piano["scelti"]:
        print("-", nome)
