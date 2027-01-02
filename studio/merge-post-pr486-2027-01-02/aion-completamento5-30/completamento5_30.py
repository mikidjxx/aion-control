#!/usr/bin/env python3
"""Completamento5-30 AION: ottimizzatore esatto del percorso qualita' >=64.

Non dichiara la qualita' gia' raggiunta: seleziona il sottoinsieme a costo
minimo di interventi di completamento/fusione i cui guadagni-obiettivo,
se misurati nella proof unica successiva, portano il livello pesato da
58.6 ad almeno 64.0. Ricerca esaustiva deterministica su 14 interventi,
vincoli dipendenze, onde anti-contesa (max 1 job pesante, RAM <=5200 MB),
regole dure fail-closed.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from dataclasses import dataclass
from pathlib import Path

# Assi/pesi correnti barra crescita dopo fusione unica (58.6/100).
ASSI = {
    "forme": (45, 20),
    "acting": (52, 20),
    "movimenti": (64, 15),
    "shader": (68, 15),
    "ambienti": (56, 10),
    "colori": (76, 10),
    "suoni_vfx": (62, 10),
}
TARGET = 64.0
RAM_MAX_MB = 5200
REGOLE_DURE = {
    "carta_spesa": False,
    "youtube_diretto": False,
    "everx": False,
    "minimax_hunyuan_ue": False,
    "kaggle_pubblicabile": False,
}


@dataclass(frozen=True)
class Intervento:
    id: str
    nome: str
    asse: str
    guadagno: float       # punti-asse obiettivo, da rimisurare in proof fusa
    costo_min: int        # minuti modello VM contesa
    ram_mb: int
    pesante: bool
    dipendenze: tuple[str, ...] = ()
    prova: str = ""       # gate che deve confermare il guadagno


INTERVENTI = [
    Intervento("sculpt_teste_mani_glb", "Sculpt teste/mani su GLB v004", "forme", 6, 95, 4200, True, (), "forme>=51 in proof fusa"),
    Intervento("strand_criniera_pelo", "Strand criniera/pelo in scena", "forme", 4, 80, 3900, True, ("sculpt_teste_mani_glb",), "forme>=55, niente blocchi"),
    Intervento("shapekey_bocca_brow", "Shapekey bocca/brow/occhio rosso", "acting", 5, 70, 3100, True, ("sculpt_teste_mani_glb",), "acting>=57 camera vicina"),
    Intervento("mani_acting_grip", "Mani acting + grip IK morso", "acting", 3, 55, 2400, False, ("shapekey_bocca_brow",), "acting>=60 margini>=24px"),
    Intervento("ambienti_godot_depth", "Ambienti Godot depth 1/Z vera", "ambienti", 5, 75, 3600, True, (), "ambienti>=61 parallasse monotona"),
    Intervento("pubblico_lava_3d", "Pubblico/lava 3D istanziati", "ambienti", 3, 50, 2600, False, ("ambienti_godot_depth",), "ambienti>=64"),
    Intervento("ik_fisica_rig", "IK+fisica sul rig (foot plant/recoil)", "movimenti", 4, 60, 2800, False, (), "movimenti>=68 slide/penetrazione 0"),
    Intervento("cloth_secondario", "Cloth cravatta/criniera secondario", "movimenti", 2, 45, 2200, False, ("ik_fisica_rig",), "movimenti>=70 residuo cloth<2%"),
    Intervento("pbr_texture_in_scena", "PBR/texture/emissive in scena", "shader", 3, 50, 2700, False, ("ambienti_godot_depth",), "shader>=71 dettaglio in scena"),
    Intervento("ssr_fog_depth_vera", "SSR+fog su depth vera", "shader", 2, 55, 3000, True, ("pbr_texture_in_scena",), "shader>=73"),
    Intervento("vfx_particelle_occluse", "Particelle occluse da depth", "suoni_vfx", 3, 45, 2300, False, ("ambienti_godot_depth",), "suoni_vfx>=65 frozen 0"),
    Intervento("audio_sync_lufs", "Audio sync beat -14 LUFS", "suoni_vfx", 2, 25, 900, False, (), "suoni_vfx>=64 -14 LUFS"),
    Intervento("palette_grade64", "Palette+grade 64 micro-strati", "colori", 2, 20, 800, False, (), "colori>=78 clipping<8%"),
    Intervento("camera_angolazioni", "Angolazioni/inquadrature picchi", "acting", 2, 35, 1500, False, ("shapekey_bocca_brow",), "acting+2 soggetti 25-60% quadro"),
]


def livello(assi: dict[str, tuple[float, float]]) -> float:
    return round(sum(s * w for s, w in assi.values()) / sum(w for _, w in assi.values()), 4)


def applica(scelti: list[Intervento]) -> dict[str, tuple[float, float]]:
    assi = {k: (float(s), float(w)) for k, (s, w) in ASSI.items()}
    for it in scelti:
        s, w = assi[it.asse]
        assi[it.asse] = (min(100.0, s + it.guadagno), w)
    return assi


def valido(scelti: list[Intervento]) -> bool:
    ids = {i.id for i in scelti}
    return all(set(i.dipendenze) <= ids for i in scelti)


def ottimizza(target: float = TARGET) -> dict:
    """Ricerca esaustiva: costo minimo, poi RAM totale minima, poi id."""
    migliore = None
    for r in range(len(INTERVENTI) + 1):
        for combo in itertools.combinations(INTERVENTI, r):
            scelti = list(combo)
            if not valido(scelti):
                continue
            liv = livello(applica(scelti))
            if liv < target:
                continue
            chiave = (sum(i.costo_min for i in scelti),
                      sum(i.ram_mb for i in scelti),
                      tuple(sorted(i.id for i in scelti)))
            if migliore is None or chiave < migliore[0]:
                migliore = (chiave, scelti, liv)
    if migliore is None:
        raise RuntimeError("nessun percorso verso il target")
    _, scelti, liv = migliore
    return {"scelti": scelti, "livello_proiettato": liv,
            "costo_min": sum(i.costo_min for i in scelti)}


def onde(scelti: list[Intervento]) -> list[list[Intervento]]:
    """Onde anti-contesa: dipendenze prima, max 1 pesante, RAM<=5200."""
    restanti = {i.id: i for i in scelti}
    fatti: set[str] = set()
    risultato: list[list[Intervento]] = []
    while restanti:
        pronti = [i for i in restanti.values() if set(i.dipendenze) <= fatti]
        if not pronti:
            raise RuntimeError("dipendenze cicliche")
        # pesanti prima (percorso critico), poi costo decrescente
        pronti.sort(key=lambda i: (not i.pesante, -i.costo_min, i.id))
        onda: list[Intervento] = []
        ram = 0
        pesanti = 0
        for i in pronti:
            if ram + i.ram_mb > RAM_MAX_MB:
                continue
            if i.pesante and pesanti >= 1:
                continue
            onda.append(i)
            ram += i.ram_mb
            pesanti += int(i.pesante)
        if not onda:  # singolo intervento oltre RAM: onda dedicata dichiarata
            onda = [pronti[0]]
        for i in onda:
            fatti.add(i.id)
            del restanti[i.id]
        risultato.append(onda)
    return risultato


def audit_cartelle(root: Path) -> dict:
    dirs = sorted(p for p in root.glob("aion-*") if p.is_dir())

    def has(p: Path, pats: list[str]) -> bool:
        return any(any(p.glob(x)) for x in pats)

    complete = sum(
        has(p, ["gate*.json"]) and has(p, ["report*.md"])
        and has(p, ["*.py", "*.mjs", "*.js"])
        and has(p, ["prima-dopo*.png", "contact*.png"])
        for p in dirs
    )
    return {"cartelle_agente": len(dirs), "complete_4su4": complete,
            "incomplete": len(dirs) - complete}


def piano() -> dict:
    base = livello({k: (float(s), float(w)) for k, (s, w) in ASSI.items()})
    opt = ottimizza()
    scelti: list[Intervento] = opt["scelti"]
    assi_dopo = applica(scelti)
    waves = onde(scelti)
    dati = {
        "livello_base_misurato": base,
        "target": TARGET,
        "livello_proiettato": opt["livello_proiettato"],
        "assi_base": {k: s for k, (s, _) in ASSI.items()},
        "assi_proiettati": {k: s for k, (s, _) in assi_dopo.items()},
        "pesi": {k: w for k, (_, w) in ASSI.items()},
        "interventi_scelti": [
            {"id": i.id, "nome": i.nome, "asse": i.asse, "guadagno": i.guadagno,
             "costo_min": i.costo_min, "ram_mb": i.ram_mb, "pesante": i.pesante,
             "dipendenze": list(i.dipendenze), "prova_richiesta": i.prova}
            for i in scelti
        ],
        "costo_totale_min_modello": opt["costo_min"],
        "makespan_onde_min_modello": sum(max(i.costo_min for i in onda) for onda in waves),
        "onde": [[i.id for i in onda] for onda in waves],
        "ram_max_onda_mb": max(sum(i.ram_mb for i in onda) for onda in waves),
        "pesanti_max_onda": max(sum(int(i.pesante) for i in onda) for onda in waves),
        "regole_dure": REGOLE_DURE,
        "audit": audit_cartelle(Path.home() / "workspace/your_files"),
        "nota": "Proiezione ottimizzata: il livello >=64 conta solo dopo proof fusa rimisurata dal Monitor.",
    }
    core = {k: v for k, v in dati.items() if k != "audit"}  # audit live varia
    dati["fingerprint"] = hashlib.sha256(
        json.dumps(core, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:16]
    return dati


if __name__ == "__main__":
    print(json.dumps(piano(), indent=2, ensure_ascii=False))
