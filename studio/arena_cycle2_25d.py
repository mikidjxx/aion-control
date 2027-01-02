"""Ciclo 2 (5 agenti + 3 ricerca): invarianti arena e indice QA.

Solo specifiche/script leggeri nel repo. Video proof e GLB v003 pesanti
restano fuori repo (workspace/your_files): qui vivono report, gate e
contratti che il render deve rispettare.
"""
import json
from pathlib import Path

QA_DIR = Path(__file__).with_name("qa_ciclo2")
COMFY_DIR = Path(__file__).with_name("comfy_workflows")

ARENA = {
    "diametro_m": 42,
    "piattaforma_raggio_m": 13,
    "fossato_m": (13, 17),
    "scala_import_obbligatoria": 0.2333333333,  # GLB arena 180 unita -> 42 m
    "aion_altezza_m": 2.6,
    "aion_lato": "sinistra",
    "rivale_altezza_m": 4.2,
    "rivale_lato": "destra",
    "scala_rivale_su_aion": 4.2 / 2.6,  # 1.615
    "megalodonte_quantita": 1,
    "rivale_occhio_sinistro": "mancante",
    "rivale_occhio_destro": "rosso",
    "aion_dente_oro": 1,
    "testo_in_scena": False,
    "flash_max_per_secondo": 3,
    "occlusione_foreground_max": 0.20,
}

RENDER_MASSIMO = {
    "stack": ["Flow manuale hero", "ZeroGPU LTX/Wan 231/300s", "Godot/Blender locale"],
    "comfy_cloud_run_gratis": 5,
    "everxcloud": "candidatura Design Partner 48h B300, selezione manuale",
    "vietati_italia": ["MiniMax H3", "Hunyuan"],
    "youtube_direct": "in pausa su richiesta di Mirko",
    "spesa": 0,
}

SOCIAL = {
    "buffer_canali": ["instagram aionstudio2027", "tiktok aionstudio2026", "youtube AionStudio"],
    "buffer_slot": "3/3 pieni, Instagram collegato e verificato 2027-01-02",
    "logo_canale_vero": "lanterna/capsula giallo-arancione con play scuro su viola, scritta aionstudio",
    "logo_mascotte": "non e il logo YouTube/TikTok, non presentarlo come tale",
}


def load_qa(name):
    return json.loads((QA_DIR / name).read_text(encoding="utf-8"))


def comfy_workflows():
    return sorted(p.name for p in COMFY_DIR.glob("comfy-shot*.json"))
