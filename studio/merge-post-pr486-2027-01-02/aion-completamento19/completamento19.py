"""Completamento19 AION: percorso minimo credibile da 58,6 a >=64.

Ottimizzatore esatto su sottoinsiemi: sceglie gli interventi di completamento
piu' economici che portano il livello proiettato ad almeno 64,5 (margine di
sicurezza sopra il target 64 di Mirko) rispettando minimi credibili sugli
assi deboli (forme>=55, acting>=60, ambienti>=62), cosi' il 64 non si
raggiunge con sola cosmetica. Regole dure fail-closed e onde anti-contesa
(max 1 job pesante, RAM <= 5200 MB) incluse nel piano.

Onesta': e' una proiezione da modello calibrato sulla barra reale 58,6;
il livello sale davvero solo quando la proof fusa viene ri-valutata dal
Monitor (pixel + semantico). Nessun sotto-agente, zero spend, niente carta.
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

# Assi reali dalla barra aggiornata (aion-barra-crescita/gate.json, 58,6)
ASSI = {
    "forme": 45, "acting": 52, "movimenti": 64, "shader": 68,
    "ambienti": 56, "colori": 76, "suoni_vfx": 62,
}
# Pesi calibrati: riproducono 58,69 ~ 58,6 dichiarato (scarto di arrotondamento)
PESI = {
    "forme": 0.19, "acting": 0.18, "movimenti": 0.16, "shader": 0.13,
    "ambienti": 0.13, "colori": 0.10, "suoni_vfx": 0.11,
}
LIVELLO_REALE = 58.6
TARGET = 64.0
TARGET_SICURO = 64.5
MINIMI = {"forme": 55, "acting": 60, "ambienti": 62}
CAP_ASSE = 85  # oltre serve sculpt/acting film-3D vero, non completamento

# Interventi di completamento: moduli gia' consegnati da fondere/applicare,
# non lavoro nuovo da zero. costo = minuti-macchina stimati, ram = MB onda.
INTERVENTI = [
    {"id": "fusione-gate-monitor", "costo": 20, "ram": 600, "pesante": False,
     "guadagni": {"movimenti": 2, "suoni_vfx": 2, "ambienti": 2},
     "cosa": "chiudere fusione proof unica: gate+report+ri-valutazione Monitor"},
    {"id": "sculpt-teste-mani-strand", "costo": 180, "ram": 4200, "pesante": True,
     "guadagni": {"forme": 10, "acting": 4},
     "cosa": "sculpt teste/mani + shell strand su GLB v004 (mai subdivision mergiate)"},
    {"id": "shapekey-acting-camera", "costo": 120, "ram": 2600, "pesante": True,
     "guadagni": {"acting": 9, "forme": 2},
     "cosa": "shapekey faccia/mascella, interno bocca, camera vicina margini >=24px"},
    {"id": "ambienti-depth-reale", "costo": 140, "ram": 3400, "pesante": True,
     "guadagni": {"ambienti": 11, "shader": 3},
     "cosa": "arena Godot depth reale, pubblico instanziato, parallasse 1/Z in scena"},
    {"id": "pbr-texture-corpi", "costo": 90, "ram": 1800, "pesante": False,
     "guadagni": {"shader": 7, "forme": 2},
     "cosa": "preset PBR + texture tileable applicati ai corpi GLB, non su sfere"},
    {"id": "fisica-ik-rig", "costo": 80, "ram": 1500, "pesante": False,
     "guadagni": {"movimenti": 7, "acting": 2},
     "cosa": "fisica Pymunk + IK foot-plant/grip agganciati al rig"},
    {"id": "particelle-fog-ssr-post", "costo": 70, "ram": 1700, "pesante": False,
     "guadagni": {"suoni_vfx": 8, "shader": 3, "ambienti": 2},
     "cosa": "particelle, volumetric fog, SSR e post 64 strati fusi nella proof"},
    {"id": "palette-color-script", "costo": 30, "ram": 500, "pesante": False,
     "guadagni": {"colori": 4},
     "cosa": "palette/color script applicati, Aion via ciano protetto"},
    {"id": "audio-sync-14lufs", "costo": 25, "ram": 500, "pesante": False,
     "guadagni": {"suoni_vfx": 4},
     "cosa": "cue audio sync ai beat, loudnorm -14 LUFS su ogni proof"},
    {"id": "camera-angolazioni", "costo": 45, "ram": 900, "pesante": False,
     "guadagni": {"acting": 3, "ambienti": 3, "movimenti": 2},
     "cosa": "angolazioni/inquadrature/prospettive con margini e 1 movimento per shot"},
    {"id": "cloth-criniera-cravatta", "costo": 60, "ram": 1200, "pesante": False,
     "guadagni": {"forme": 3, "movimenti": 3},
     "cosa": "cloth secondario criniera/cravatta/mantello sul rig"},
    {"id": "emissive-beat", "costo": 35, "ram": 700, "pesante": False,
     "guadagni": {"shader": 2, "suoni_vfx": 2},
     "cosa": "mappe emissive lava/oro/occhio guidate dai beat acting"},
]

REGOLE_DURE = [
    "niente carta, niente spesa", "YouTube diretto in pausa", "EverX evitato",
    "MiniMax/Hunyuan vietati UE", "Kaggle mai pubblicabile",
    "merge raggruppati ~5 task con approvazione Mirko",
    "invarianti arena: Aion sx 2,6m 1 dente oro, rivale dx 4,2m scala 1,615 "
    "solo occhio destro anatomico rosso, 1 megalodonte, niente testo in scena",
]


def livello(assi: dict) -> float:
    return round(sum(assi[a] * PESI[a] for a in ASSI), 2)


def applica(scelti: list[dict]) -> dict:
    assi = dict(ASSI)
    for iv in scelti:
        for asse, g in iv["guadagni"].items():
            assi[asse] = min(CAP_ASSE, assi[asse] + g)
    return assi


def ottimizza() -> dict:
    """Ricerca esatta: costo minimo con target sicuro + minimi assi deboli."""
    migliore = None
    for r in range(len(INTERVENTI) + 1):
        for combo in itertools.combinations(INTERVENTI, r):
            assi = applica(list(combo))
            if livello(assi) < TARGET_SICURO:
                continue
            if any(assi[a] < m for a, m in MINIMI.items()):
                continue
            costo = sum(iv["costo"] for iv in combo)
            if migliore is None or costo < migliore["costo"]:
                migliore = {"scelti": list(combo), "assi": assi, "costo": costo}
    return migliore


def onde(scelti: list[dict]) -> list[list[str]]:
    """Onde anti-contesa: max 1 pesante/onda, RAM <= 5200 MB."""
    restanti = sorted(scelti, key=lambda iv: -iv["costo"])
    piano = []
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for iv in list(restanti):
            if ram + iv["ram"] > 5200:
                continue
            if iv["pesante"] and pesanti >= 1:
                continue
            onda.append(iv["id"]); ram += iv["ram"]
            pesanti += 1 if iv["pesante"] else 0
            restanti.remove(iv)
        piano.append(onda)
    return piano


def audit_cartelle(base: Path) -> dict:
    """Completamento reale: quante consegne aion-* sono complete 4/4."""
    cartelle = [p for p in base.glob("aion-*") if p.is_dir()]
    complete = 0
    for p in cartelle:
        nomi = {f.name for f in p.iterdir() if f.is_file()}
        if ("gate.json" in nomi and "report.md" in nomi
                and "prima-dopo.png" in nomi
                and any(n.endswith(".py") for n in nomi)):
            complete += 1
    return {"cartelle": len(cartelle), "complete_4su4": complete,
            "incomplete": len(cartelle) - complete}


if __name__ == "__main__":
    ris = ottimizza()
    print(json.dumps({
        "livello_reale": LIVELLO_REALE, "livello_modello_base": livello(ASSI),
        "target": TARGET, "proiettato": livello(ris["assi"]),
        "assi_proiettati": ris["assi"], "costo_minuti": ris["costo"],
        "scelti": [iv["id"] for iv in ris["scelti"]],
        "onde": onde(ris["scelti"]),
    }, indent=2, ensure_ascii=False))
