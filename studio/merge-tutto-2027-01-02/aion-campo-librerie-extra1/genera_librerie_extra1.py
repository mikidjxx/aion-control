#!/usr/bin/env python3
"""CampoLibrerieExtra1 — librerie esponenziali extra AION.

Genera un catalogo deterministico di "genomi scena" componibili: 20 assi
indipendenti (ambiente, geometria, luce, materiali, acting, camera, VFX,
audio/transizione) risolvibili da seed dal motore. Il campione materializzato
serve a verificare unicita', copertura e invarianti arena; lo spazio completo
resta generabile on-demand e non viene scritto su disco.

Nota qualita': questa e' infrastruttura di libreria, non una proof film-3D.
Ogni ricetta applicata in scena deve ancora passare il gate Monitor/benchmark.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
SEED = 2027010201
SAMPLE_SIZE = 4096
PRIOR_SPACE = 2_038_431_744_000  # LibrerieExp1, 13 assi

# Ogni asse: target motore + nomi parametri + varianti originali AION.
AXES = {
    "ambiente_base": ("environment.preset", ["densita", "calore", "contrasto"], [
        "vulcano_notte", "crateri_luna", "arena_tempesta", "oasi_lava",
        "caverna_cristalli", "isola_brace", "nebbia_viola", "eclissi_rossa",
        "pioggia_cenere", "aurora_turchese", "deserto_basalto", "foresta_pietra",
        "porto_megalodonte", "circo_mostruoso", "tempio_arena", "cielo_frammentato",
    ]),
    "geometria_arena": ("arena.geometry", ["raggio", "altezza", "irregolarita"], [
        "piattaforma_radiale", "anello_spezzato", "lastre_esagonali", "gradoni_lava",
        "ponte_conteso", "craterino_centrale", "spire_perimetrali", "fossato_doppio",
        "arena_inclinata", "isole_satelliti", "portale_roccia", "tribune_anfiteatro",
    ]),
    "cielo_meteo": ("sky.weather", ["copertura", "vento", "luminosita"], [
        "stelle_fitta", "luna_grande", "nuvole_cartoon", "cenere_lenta",
        "fulmini_lontani", "aurora", "tramonto_violento", "nebbia_bassa",
        "pioggia_brace", "comete", "eclissi", "vento_spirale",
        "cielo_turchese", "tempesta_secca",
    ]),
    "pubblico_mostri": ("crowd.archetypes", ["densita", "energia", "varieta"], [
        "peluche_saltellanti", "occhi_giganti", "corna_miste", "ali_piccole",
        "tentacoli", "denti_sorriso", "cristalli_vivi", "funghi_mostro",
        "robot_roccia", "squali_terra", "gufi_arena", "blob_colorati",
        "scheletri_cartoon", "draghetti", "criceti_tifosi", "maschere_lava",
    ]),
    "acqua_fossato": ("moat.water", ["onda", "trasparenza", "riflesso"], [
        "turchese_calma", "onde_anello", "schiuma_bianca", "riflesso_luna",
        "corrente_spirale", "bolle_salita", "superficie_vetro", "increspatura_vento",
        "bagliore_plancton", "scia_megalodonte",
    ]),
    "lava_energia": ("lava.energy", ["flusso", "bagliore", "pulsazione"], [
        "crepe_sottili", "canali_ramificati", "colata_lenta", "laghetto_bordo",
        "geyser_brace", "anello_pulsante", "vene_oro", "crosta_nera",
        "fontana_scintille", "fiume_laterale", "pietre_incandescenti", "eruzione_lontana",
    ]),
    "foreground": ("foreground.props", ["occlusione", "scala", "sfocatura"], [
        "rocce_lava", "cristalli_oro", "ossa_cartoon", "torce", "catene_arena",
        "piante_pietra", "bokeh_brace", "nebbia_bassa", "scudi_rotti",
        "corna_giganti", "fumo_laterale", "detriti_volanti",
    ]),
    "profondita_strati": ("depth.layers", ["separazione", "parallasse", "atmosfera"], [
        "sette_strati", "nove_strati", "nebbia_profondita", "silhouette_lontane",
        "vulcano_triplo", "tribune_profonde", "foreground_forte", "aria_turchese",
        "ombra_lunga", "prospettiva_bassa",
    ]),
    "luce_key": ("light.key", ["intensita", "temperatura", "morbidezza"], [
        "key_oro", "key_luna", "key_lava", "key_tempesta", "key_tramonto",
        "key_turchese", "key_rossa", "key_bianca_morbida", "key_laterale",
        "key_alta", "key_bassa", "key_sweep",
    ]),
    "luce_rim_fill": ("light.rim_fill", ["rim", "fill", "contrasto"], [
        "rim_oro_viola", "rim_rosso_blu", "rim_turchese", "fill_viola",
        "fill_luna", "bounce_lava", "bounce_acqua", "controluce_forte",
        "softbox_invisibile", "ombra_cinematica",
    ]),
    "palette_grade": ("grade.palette", ["saturazione", "calore", "contrasto"], [
        "mecha_vivido", "notte_viola_oro", "lava_turchese", "tramonto_cartoon",
        "blu_squalo", "rosso_arena", "verde_mostro", "pastello_scuro",
        "oro_cinematico", "freddo_lunare", "caldo_brace", "contrasto_film",
        "cel_pulito", "neon_morbido", "terra_vulcanica", "aurora_pop",
    ]),
    "materiali_superficie": ("materials.surface", ["rugosita", "usura", "dettaglio"], [
        "basalto_bagnato", "pelle_squalo", "smoking_seta", "oro_graffiato",
        "pelo_carbone", "pelo_marrone", "denti_avorio", "cristallo",
        "roccia_porosa", "metallo_arena", "acqua_vetro", "lava_crosta",
        "cuoio_cravatta", "pietra_lisciata",
    ]),
    "pelo_shell_strand": ("fur.shell_strand", ["strati", "lunghezza", "vento"], [
        "criniera_sole", "criniera_vento", "criniera_bagnata", "pelo_spalle",
        "pelo_petto", "ciocche_curvate", "shell_densa", "strand_lunghi",
        "pelo_elettrico", "criniera_brace", "pelo_nebbia", "criniera_eroica",
    ]),
    "posa_corpo": ("acting.body_pose", ["energia", "squash", "equilibrio"], [
        "faceoff", "crouch_morso", "ruggito_petto", "affondo", "recoil",
        "salto_vittoria", "chest_beat", "guardia_bassa", "torsione",
        "atterraggio", "scivolata", "presa_roccia", "spinta", "caduta_dizzy",
        "pose_eroica", "minaccia_lenta", "rimbalzo", "anticipazione",
    ]),
    "acting_faccia": ("acting.face", ["intensita", "asimmetria", "timing"], [
        "ruggito", "morso", "grin_oro", "brow_rabbia", "occhio_rosso",
        "sorpresa", "dizzy", "determinazione", "paura_comica", "trionfo",
        "blink_lento", "muso_arricciato", "mascella_serrata", "sguardo_laterale",
        "urlo_silenzioso", "sorriso_minaccia",
    ]),
    "mani_grip": ("acting.hands_grip", ["apertura", "forza", "precisione"], [
        "artigli_aperti", "pugno", "grip_roccia", "palmo_spinta", "pinch",
        "presa_braccio", "mani_ruggito", "dita_tese", "grip_terra",
        "blocco", "afferra_coda", "mani_vittoria", "nocche_terra", "presa_doppia",
    ]),
    "movimento_peso": ("motion.weight", ["velocita", "inerzia", "contatto"], [
        "peso_gigante", "rimbalzo_cartoon", "anticipazione_lunga", "overshoot",
        "follow_through", "foot_plant", "scivolata_controllata", "salto_arco",
        "atterraggio_polvere", "torsione_elastica", "lean_potenza", "shake_impatto",
        "slow_peak", "snap_chiusura", "onda_pubblico", "respiro_idle",
    ]),
    "camera_lente_movimento": ("camera.shot", ["focale", "movimento", "vicinanza"], [
        "push_in_basso", "dolly_laterale", "orbit_breve", "crane_down",
        "close_morso", "close_occhio", "wide_arena", "tele_compressione",
        "grandangolo_eroico", "tracking_affondo", "pullback_vittoria",
        "pan_pubblico", "tilt_vulcano", "handheld_morbido",
    ]),
    "vfx_potere": ("vfx.power", ["intensita", "densita", "durata"], [
        "anelli_ruggito", "cono_oro", "beam_occhio", "shockwave_morso",
        "scintille_denti", "polvere_atterraggio", "brace_spirale", "onde_acqua",
        "cristalli_rotti", "aura_oro", "aura_rossa", "fulmine_arena",
        "fumo_vulcano", "stelle_dizzy", "trail_artigli", "esplosione_morbida",
    ]),
    "transizione_audio": ("edit.transition_audio", ["energia", "sync", "durata"], [
        "iris_ruggito", "bite_chomp", "zoom_occhio", "wipe_lava", "wipe_acqua",
        "dissolve_brace", "gate_arena", "match_morso", "cut_impatto",
        "whip_pan", "flash_controllato", "silenzio_picco", "boom_slam",
        "sparkle_vittoria",
    ]),
}

INVARIANTS = {
    "aion_lato": "sinistra",
    "aion_altezza_m": 2.6,
    "rivale_lato": "destra",
    "rivale_altezza_m": 4.2,
    "scala_rivale_su_aion": 1.615,
    "megalodonti": 1,
    "denti_oro_aion": 1,
    "occhio_rosso_rivale": "solo_destro_anatomico",
    "occhio_sinistro_rivale": "mancante_cicatrice_chiusa",
    "testo_in_scena": False,
    "movimenti_camera_per_shot": 1,
    "flash_max_per_secondo": 3,
    "audio_target_lufs": -14,
}


def option_params(axis_index: int, option_index: int, count: int, names: list[str]) -> dict[str, float]:
    """Parametri normalizzati deterministici e interpretabili dal motore."""
    base = option_index / max(1, count - 1)
    values = [
        0.15 + 0.85 * base,
        0.15 + 0.85 * ((option_index * 5 + axis_index * 3) % count) / max(1, count - 1),
        0.15 + 0.85 * ((option_index * 7 + axis_index) % count) / max(1, count - 1),
    ]
    return {name: round(value, 4) for name, value in zip(names, values)}


def build_catalog() -> dict:
    axes = {}
    for axis_index, (axis, (target, param_names, labels)) in enumerate(AXES.items()):
        axes[axis] = {
            "target_motore": target,
            "parametri": param_names,
            "opzioni": [
                {
                    "id": f"{axis}:{index:02d}:{label}",
                    "nome": label,
                    "controlli": option_params(axis_index, index, len(labels), param_names),
                }
                for index, label in enumerate(labels)
            ],
        }
    space = math.prod(len(labels) for _, _, labels in AXES.values())
    return {
        "nome": "AION Campo Librerie Extra 1 — genomi scena componibili",
        "versione": 1,
        "seed_base": SEED,
        "assi": len(AXES),
        "opzioni_totali": sum(len(labels) for _, _, labels in AXES.values()),
        "spazio_ricette": space,
        "spazio_precedente_librerie_exp1": PRIOR_SPACE,
        "crescita_vs_exp1": round(space / PRIOR_SPACE, 2),
        "profilo_invarianti": "arena_v1",
        "invarianti_obbligatorie": INVARIANTS,
        "catalogo_assi": axes,
        "uso_motore": "seed -> scelta opzione per asse -> controlli normalizzati -> layout Godot/Blender -> gate Monitor",
        "gap_qualita": "Libreria parametrica: non e' film-3D finche' applicata e verificata in scena.",
    }


def generate_sample(catalog: dict) -> list[dict]:
    rng = random.Random(SEED)
    axis_names = list(AXES)
    options = {
        axis: [item["id"] for item in catalog["catalogo_assi"][axis]["opzioni"]]
        for axis in axis_names
    }
    controls = {
        item["id"]: item["controlli"]
        for axis in axis_names
        for item in catalog["catalogo_assi"][axis]["opzioni"]
    }

    tuples: list[tuple[str, ...]] = []
    seen: set[tuple[str, ...]] = set()

    # Prime ricette: copertura garantita di ogni opzione su ogni asse.
    coverage_rounds = max(len(options[axis]) for axis in axis_names)
    for round_index in range(coverage_rounds):
        recipe = tuple(
            options[axis][(round_index + axis_index * 3) % len(options[axis])]
            for axis_index, axis in enumerate(axis_names)
        )
        if recipe not in seen:
            seen.add(recipe)
            tuples.append(recipe)

    while len(tuples) < SAMPLE_SIZE:
        recipe = tuple(rng.choice(options[axis]) for axis in axis_names)
        if recipe not in seen:
            seen.add(recipe)
            tuples.append(recipe)

    rng.shuffle(tuples)
    sample = []
    for index, recipe in enumerate(tuples):
        all_values = [value for option_id in recipe for value in controls[option_id].values()]
        sample.append({
            "id": f"extra1-{index:04d}",
            "seed": SEED + index,
            "assi": dict(zip(axis_names, recipe)),
            "controlli_aggregati": {
                "energia_media": round(sum(all_values) / len(all_values), 4),
                "densita_media": round(sum(all_values[0::3]) / len(all_values[0::3]), 4),
                "calore_medio": round(sum(all_values[1::3]) / len(all_values[1::3]), 4),
                "contrasto_medio": round(sum(all_values[2::3]) / len(all_values[2::3]), 4),
            },
            "invarianti_id": "arena_v1",
            "qa_richiesta": ["gate_monitor", "identita", "scala", "margini", "frozen_0", "audio_sync"],
        })
    return sample


def canonical_hash(value) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def lerp_color(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def option_index(recipe: dict, axis: str) -> int:
    return int(recipe["assi"][axis].split(":")[1])


def draw_tile(draw: ImageDraw.ImageDraw, box, recipe: dict, index: int) -> None:
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    controls = recipe["controlli_aggregati"]
    calore = controls["calore_medio"]
    energia = controls["energia_media"]
    palettes = [
        ((16, 14, 72), (0, 120, 145)), ((58, 16, 92), (255, 105, 35)),
        ((8, 42, 86), (0, 190, 175)), ((74, 24, 72), (255, 70, 95)),
        ((20, 58, 58), (150, 220, 90)), ((42, 20, 18), (255, 155, 45)),
        ((24, 18, 96), (130, 90, 255)), ((6, 28, 58), (70, 170, 255)),
    ]
    sky_top, sky_bottom = palettes[option_index(recipe, "palette_grade") % len(palettes)]
    sky_bottom = lerp_color(sky_bottom, (255, 140, 45), calore * 0.25)
    for yy in range(y0, y1):
        t = (yy - y0) / max(1, h - 1)
        draw.line([(x0, yy), (x1, yy)], fill=lerp_color(sky_top, sky_bottom, t))

    rng = random.Random(recipe["seed"])
    # Stelle/brace e pubblico: densita' derivata dalla ricetta.
    for _ in range(18 + int(energia * 30)):
        px, py = rng.randint(x0 + 4, x1 - 4), rng.randint(y0 + 4, y0 + int(h * 0.48))
        r = rng.choice([1, 1, 2])
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(255, 224, 130))
    # Luna/nuvole secondo asse cielo.
    cielo = option_index(recipe, "cielo_meteo")
    if cielo % 3 == 0:
        draw.ellipse([x0 + w*.81, y0 + h*.07, x0 + w*.90, y0 + h*.23], fill=(255, 238, 180))
    elif cielo % 3 == 1:
        for cx, cy, scale in [(0.18, 0.16, 1.0), (0.72, 0.12, 0.8)]:
            draw.ellipse([x0 + w*(cx-.11*scale), y0 + h*(cy-.05), x0 + w*(cx+.11*scale), y0 + h*(cy+.07)],
                         fill=(235, 225, 255))
    crowd_rows = 2 + option_index(recipe, "pubblico_mostri") % 3
    crowd_cols = 10 + option_index(recipe, "pubblico_mostri") % 7
    crowd_colors = [(255, 92, 120), (70, 220, 190), (255, 190, 55), (150, 110, 255), (120, 230, 90)]
    color_shift = option_index(recipe, "pubblico_mostri") % len(crowd_colors)
    for row in range(crowd_rows):
        yy = y0 + int(h * (0.40 + row * 0.055))
        for col in range(crowd_cols):
            px = x0 + int((col + 0.5) * w / crowd_cols) + rng.randint(-3, 3)
            color = crowd_colors[(col + row + color_shift) % len(crowd_colors)]
            draw.ellipse([px - 5, yy - 5, px + 5, yy + 5], fill=color)
            draw.ellipse([px - 2, yy - 2, px, yy], fill=(20, 18, 35))

    # Vulcano, fossato turchese, piattaforma: posizione/colore da ricetta.
    volcano_x = 0.42 + (option_index(recipe, "ambiente_base") % 5) * 0.04
    volcano_h = 0.13 + (option_index(recipe, "geometria_arena") % 4) * 0.025
    draw.polygon([(x0 + w * (volcano_x - .17), y0 + h * 0.48), (x0 + w * volcano_x, y0 + h * volcano_h),
                  (x0 + w * (volcano_x + .17), y0 + h * 0.48)], fill=(48, 35, 66))
    draw.line([(x0 + w * volcano_x, y0 + h * (volcano_h + .02)), (x0 + w * (volcano_x - .03), y0 + h * 0.46)],
              fill=(255, 105, 25), width=max(2, w // 55))
    water_colors = [(0, 151, 170), (0, 185, 190), (20, 120, 190), (0, 170, 150)]
    draw.rectangle([x0, y0 + h * 0.62, x1, y1],
                   fill=water_colors[option_index(recipe, "acqua_fossato") % len(water_colors)])
    platform_colors = [(54, 48, 72), (72, 52, 58), (42, 62, 72), (66, 58, 42)]
    draw.ellipse([x0 + w * 0.08, y0 + h * 0.58, x0 + w * 0.92, y0 + h * 0.96],
                 fill=platform_colors[option_index(recipe, "geometria_arena") % len(platform_colors)],
                 outline=(255, 190, 55), width=3)
    for _ in range(4 + option_index(recipe, "lava_energia") % 9):
        px, py = rng.randint(x0 + int(w * .18), x0 + int(w * .82)), rng.randint(y0 + int(h * .68), y0 + int(h * .88))
        draw.line([(px, py), (px + rng.randint(-22, 22), py + rng.randint(-5, 8))],
                  fill=(255, 116, 28), width=2)

    # Pinna unico megalodonte.
    fin_x = x0 + w * (0.12 + 0.08 * (index % 3))
    draw.polygon([(fin_x, y0 + h * .68), (fin_x + w * .06, y0 + h * .55),
                  (fin_x + w * .11, y0 + h * .68)], fill=(25, 70, 95))

    # Aion sinistra (criniera oro/testa squalo) e rivale destra piu' grande.
    # Posa/camera della ricetta spostano soggetti e altezza senza rompere scala/asse.
    pose = option_index(recipe, "posa_corpo")
    camera = option_index(recipe, "camera_lente_movimento")
    subject_scale = 0.92 + (camera % 4) * 0.05
    ax = x0 + w * (0.31 + (pose % 3) * 0.025)
    ay = y0 + h * (0.76 - (pose % 4) * 0.018)
    # Criniera a ciocche triangolari, non disco piatto.
    mane_r = w * .095 * subject_scale
    for spike in range(14):
        angle = spike / 14 * math.tau
        sx, sy = ax + math.cos(angle) * mane_r, ay - h*.165 + math.sin(angle) * mane_r * 1.02
        draw.polygon([(ax, ay - h*.165), (sx - 7, sy), (sx + 7, sy)], fill=(245, 166, 35))
    draw.ellipse([ax - w*.064, ay - h*.255, ax + w*.064, ay - h*.080], fill=(37, 145, 165))
    draw.polygon([(ax + w*.035, ay - h*.19), (ax + w*.085, ay - h*.145), (ax + w*.035, ay - h*.115)],
                 fill=(37, 145, 165))  # muso verso rivale
    draw.ellipse([ax + w*.018, ay - h*.185, ax + w*.034, ay - h*.165], fill=(255, 215, 70))
    draw.arc([ax + w*.015, ay - h*.155, ax + w*.075, ay - h*.095], 15, 145, fill=(20, 35, 55), width=3)
    draw.ellipse([ax + w*.048, ay - h*.125, ax + w*.060, ay - h*.105], fill=(255, 215, 70))  # 1 dente oro
    draw.rounded_rectangle([ax - w*.052, ay - h*.10, ax + w*.052, ay + h*.14], radius=9, fill=(18, 20, 42))
    draw.polygon([(ax, ay - h*.095), (ax - w*.024, ay + h*.08), (ax + w*.024, ay + h*.08)], fill=(255, 190, 55))
    arm_lift = (option_index(recipe, "mani_grip") % 4) * h * .018
    draw.line([(ax - w*.045, ay - h*.05), (ax - w*.105, ay + h*.035 - arm_lift)], fill=(37, 145, 165), width=9)
    draw.line([(ax + w*.045, ay - h*.05), (ax + w*.105, ay - h*.015 - arm_lift)], fill=(37, 145, 165), width=9)
    draw.ellipse([ax - w*.12, ay + h*.015 - arm_lift, ax - w*.09, ay + h*.055 - arm_lift], fill=(37, 145, 165))
    draw.ellipse([ax + w*.09, ay - h*.035 - arm_lift, ax + w*.12, ay + h*.005 - arm_lift], fill=(37, 145, 165))

    rx = x0 + w * (0.68 - (pose % 3) * 0.018)
    ry = y0 + h * (0.72 - (pose % 3) * 0.014)
    # Pelo rivale a tratti brevi attorno a spalle/testa.
    for fur in range(18):
        angle = fur / 18 * math.tau
        fx, fy = rx + math.cos(angle) * w*.105, ry - h*.20 + math.sin(angle) * h*.105
        draw.line([(rx, ry - h*.20), (fx, fy)], fill=(73, 48, 38), width=5)
    draw.ellipse([rx - w*.088, ry - h*.345, rx + w*.088, ry - h*.105], fill=(112, 76, 55))
    draw.ellipse([rx - w*.056, ry - h*.245, rx + w*.056, ry - h*.110], fill=(150, 105, 76))
    draw.rounded_rectangle([rx - w*.095, ry - h*.14, rx + w*.095, ry + h*.18], radius=12, fill=(55, 39, 34))
    draw.ellipse([rx - w*.055, ry - h*.12, rx + w*.055, ry + h*.08], fill=(150, 105, 76))
    draw.line([(rx - w*.085, ry - h*.08), (rx - w*.145, ry + h*.08 - arm_lift)], fill=(73, 48, 38), width=13)
    draw.line([(rx + w*.085, ry - h*.08), (rx + w*.145, ry + h*.04)], fill=(73, 48, 38), width=13)
    # Solo occhio destro anatomico rosso (a sinistra nel disegno frontale); sinistro cicatrice.
    draw.ellipse([rx - w*.048, ry - h*.245, rx - w*.026, ry - h*.222], fill=(255, 35, 35))
    draw.line([(rx + w*.028, ry - h*.25), (rx + w*.052, ry - h*.22)], fill=(35, 25, 25), width=3)
    draw.arc([rx - w*.04, ry - h*.205, rx + w*.04, ry - h*.135], 20, 160, fill=(45, 28, 24), width=3)

    # VFX da asse ricetta: anelli oro / beam rosso / scintille / shockwave.
    vfx = option_index(recipe, "vfx_potere") % 4
    if vfx == 0:
        for rr in (0.10, 0.15, 0.20):
            draw.ellipse([ax - w*rr, ay - h*(.10+rr), ax + w*rr, ay + h*(rr-.02)],
                         outline=(255, 205, 55), width=3)
    elif vfx == 1:
        draw.line([(rx - w*.037, ry - h*.233), (ax + w*.08, ay - h*.14)], fill=(255, 45, 45), width=5)
    elif vfx == 2:
        for _ in range(18):
            px, py = rng.randint(x0 + int(w*.25), x0 + int(w*.78)), rng.randint(y0 + int(h*.35), y0 + int(h*.72))
            draw.line([(px-5, py), (px+5, py)], fill=(255, 225, 120), width=2)
    else:
        draw.ellipse([x0 + w*.18, y0 + h*.70, x0 + w*.84, y0 + h*.94], outline=(255, 150, 55), width=4)
        draw.ellipse([x0 + w*.28, y0 + h*.75, x0 + w*.74, y0 + h*.90], outline=(255, 215, 90), width=3)
    # Foreground da ricetta, occlusione contenuta ai bordi.
    foreground = option_index(recipe, "foreground") % 3
    if foreground == 0:
        draw.polygon([(x0, y1), (x0 + w*.13, y0 + h*.82), (x0 + w*.22, y1)], fill=(38, 30, 48))
        draw.polygon([(x1, y1), (x1 - w*.12, y0 + h*.84), (x1 - w*.20, y1)], fill=(38, 30, 48))
    elif foreground == 1:
        for fx in (0.06, 0.92):
            draw.polygon([(x0 + w*fx, y1), (x0 + w*(fx+.025), y0 + h*.86), (x0 + w*(fx+.05), y1)],
                         fill=(255, 190, 55))
    else:
        for _ in range(10):
            px, py = rng.randint(x0 + 5, x1 - 5), rng.randint(y0 + int(h*.72), y1 - 5)
            draw.ellipse([px-3, py-3, px+3, py+3], fill=(255, 160, 60))
    draw.rectangle(box, outline=(255, 255, 255), width=2)


def image_metrics(image: Image.Image) -> dict:
    small = image.resize((320, 200)).convert("RGB")
    pixels = list(small.getdata())
    saturation = []
    luminance = []
    for r, g, b in pixels:
        mx, mn = max(r, g, b), min(r, g, b)
        saturation.append(0 if mx == 0 else (mx - mn) / mx)
        luminance.append((0.2126 * r + 0.7152 * g + 0.0722 * b) / 255)
    grads = []
    w, h = small.size
    for y in range(h):
        for x in range(w - 1):
            grads.append(abs(luminance[y * w + x + 1] - luminance[y * w + x]))
    mean_lum = sum(luminance) / len(luminance)
    contrast = math.sqrt(sum((v - mean_lum) ** 2 for v in luminance) / len(luminance))
    return {
        "saturazione_media": round(sum(saturation) / len(saturation), 4),
        "dettaglio_gradiente": round(sum(grads) / len(grads), 4),
        "contrasto_luminanza": round(contrast, 4),
    }


def draw_proof(catalog: dict, sample: list[dict]) -> tuple[Path, dict]:
    image = Image.new("RGB", (1600, 1040), (10, 10, 34))
    draw = ImageDraw.Draw(image)
    draw.text((42, 28), "AION — Campo Librerie Extra 1", font=font(42, True), fill=(255, 205, 55))
    draw.text((42, 82), "Genomi scena componibili da seed: infrastruttura libreria, gate Monitor ancora obbligatorio in scena",
              font=font(24), fill=(235, 238, 255))

    # Pannello prima/dopo numerico.
    draw.rounded_rectangle([42, 132, 1558, 300], radius=24, fill=(24, 22, 62), outline=(124, 92, 255), width=3)
    draw.text((72, 154), "PRIMA  LibrerieExp1", font=font(27, True), fill=(170, 220, 255))
    draw.text((72, 196), "13 assi  •  2.038.431.744.000 ricette", font=font(30), fill=(255, 255, 255))
    draw.text((72, 240), "pattern/layout arena", font=font(23), fill=(205, 210, 235))
    draw.text((760, 178), "➜", font=font(54, True), fill=(255, 205, 55))
    draw.text((858, 154), "DOPO  Extra 1", font=font(27, True), fill=(255, 205, 55))
    space = catalog["spazio_ricette"]
    draw.text((858, 198), f"20 assi  •  {space:,} ricette".replace(",", "."), font=font(23), fill=(255, 255, 255))
    draw.text((858, 240), f"{catalog['opzioni_totali']} opzioni  •  crescita ×{catalog['crescita_vs_exp1']:,.0f}".replace(",", "."),
              font=font(23), fill=(205, 210, 235))

    draw.text((42, 326), "12 ricette campione materializzate — variazioni ambiente / luce / acting / VFX",
              font=font(27, True), fill=(255, 255, 255))
    tile_w, tile_h, gap = 365, 205, 18
    start_x, start_y = 42, 374
    for index, recipe in enumerate(sample[:12]):
        col, row = index % 4, index // 4
        x0 = start_x + col * (tile_w + gap)
        y0 = start_y + row * (tile_h + gap)
        draw_tile(draw, (x0, y0, x0 + tile_w, y0 + tile_h), recipe, index)

    path = OUT / "prima-dopo-librerie-extra1.png"
    image.save(path, optimize=True)
    return path, image_metrics(image)


def main() -> None:
    catalog = build_catalog()
    sample = generate_sample(catalog)
    sample_again = generate_sample(catalog)

    axis_names = list(AXES)
    tuples = [tuple(recipe["assi"][axis] for axis in axis_names) for recipe in sample]
    coverage = {}
    for axis in axis_names:
        counts = {option: 0 for option in [item["id"] for item in catalog["catalogo_assi"][axis]["opzioni"]]}
        for recipe in sample:
            counts[recipe["assi"][axis]] += 1
        coverage[axis] = {"opzioni": len(counts), "minimo": min(counts.values()), "massimo": max(counts.values())}

    # Diversita' deterministica su coppie lontane del campione.
    pair_distances = []
    for i in range(256):
        a, b = tuples[i], tuples[i + 2048]
        pair_distances.append(sum(x != y for x, y in zip(a, b)) / len(axis_names))
    diversity = sum(pair_distances) / len(pair_distances)

    proof_path, metrics = draw_proof(catalog, sample)
    catalog_path = OUT / "catalogo-librerie-extra1.json"
    sample_path = OUT / "campione-4096-ricette-extra1.json"
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with sample_path.open("w", encoding="utf-8") as handle:
        handle.write("[\n")
        for index, recipe in enumerate(sample):
            suffix = ",\n" if index < len(sample) - 1 else "\n"
            handle.write(json.dumps(recipe, ensure_ascii=False, separators=(",", ":")) + suffix)
        handle.write("]\n")

    checks = {
        "assi_20": catalog["assi"] == 20,
        "spazio_superiore_exp1": catalog["spazio_ricette"] > PRIOR_SPACE,
        "campione_4096": len(sample) == SAMPLE_SIZE,
        "ricette_uniche_4096": len(set(tuples)) == SAMPLE_SIZE,
        "copertura_ogni_opzione": all(item["minimo"] > 0 for item in coverage.values()),
        "deterministico_seed": canonical_hash(sample) == canonical_hash(sample_again),
        "invarianti_tutte": all(recipe["invarianti_id"] == catalog["profilo_invarianti"] for recipe in sample),
        "diversita_media_almeno_0_85": diversity >= 0.85,
        "proof_esiste": proof_path.exists() and proof_path.stat().st_size > 50_000,
        "catalogo_e_campione_scritti": catalog_path.exists() and sample_path.exists(),
    }
    gate = {
        "campo": "CampoLibrerieExtra1",
        "gate_libreria": "PASS" if all(checks.values()) else "FAIL",
        "gate_monitor_film3d": "NON_VALUTATO_IN_SCENA",
        "checks": checks,
        "assi": catalog["assi"],
        "opzioni_totali": catalog["opzioni_totali"],
        "spazio_ricette": catalog["spazio_ricette"],
        "crescita_vs_librerie_exp1": catalog["crescita_vs_exp1"],
        "campione_materializzato": len(sample),
        "ricette_uniche": len(set(tuples)),
        "copertura_minima_per_opzione": min(item["minimo"] for item in coverage.values()),
        "diversita_media_coppie": round(diversity, 4),
        "hash_campione_sha256": canonical_hash(sample),
        "metriche_proof": metrics,
        "file": {
            "proof": proof_path.name,
            "catalogo": catalog_path.name,
            "campione": sample_path.name,
            "generatore": Path(__file__).name,
        },
        "dimensioni_byte": {
            "proof": proof_path.stat().st_size,
            "catalogo": catalog_path.stat().st_size,
            "campione": sample_path.stat().st_size,
        },
        "gap_onesto": "Numeri combinatori e proof schematica non sono qualita film-3D; applicare in Godot/Blender e passare gate Monitor Mecha Cat.",
        "zero_spend": True,
        "merge": "non_eseguito",
    }
    gate_path = OUT / "gate.json"
    gate_path.write_text(json.dumps(gate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = f"""# CampoLibrerieExtra1 — librerie esponenziali extra

## Risultato

- **20 assi componibili** e **{catalog['opzioni_totali']} opzioni** originali AION: ambiente, geometria arena, cielo/meteo, pubblico, acqua, lava, foreground, profondita', luci, palette, materiali, pelo shell/strand, posa, faccia, mani/grip, peso/movimento, camera, VFX e transizione/audio.
- Spazio generabile da seed: **{f"{catalog['spazio_ricette']:,}".replace(',', '.')} ricette**, contro 2.038.431.744.000 di LibrerieExp1: crescita **×{f"{catalog['crescita_vs_exp1']:,.0f}".replace(',', '.')}**.
- Campione materializzato: **4.096 ricette uniche**, copertura di ogni opzione, diversita' media coppie **{diversity:.4f}**, generazione deterministica verificata con hash.
- Ogni ricetta porta controlli normalizzati per il motore, QA richiesta e riferimento al profilo invarianti arena `arena_v1` definito nel catalogo: Aion sinistra 2,6 m, rivale destra 4,2 m, scala 1,615, esattamente 1 megalodonte, 1 dente oro, solo occhio destro rivale rosso, sinistro mancante/cicatrice, niente testo in scena, 1 movimento camera, flash max 3/s, audio target -14 LUFS.
- Gate libreria: **{gate['gate_libreria']}**. Metriche proof: saturazione {metrics['saturazione_media']}, dettaglio gradiente {metrics['dettaglio_gradiente']}, contrasto {metrics['contrasto_luminanza']}.

## File

- `prima-dopo-librerie-extra1.png` — confronto prima/dopo e 12 ricette campione.
- `catalogo-librerie-extra1.json` — assi, opzioni, target motore e controlli.
- `campione-4096-ricette-extra1.json` — campione verificato, una ricetta per riga.
- `genera_librerie_extra1.py` — generatore deterministico riproducibile.
- `gate.json` — controlli e hash.

## Gap onesto / prossimo passo

Questa espansione e' **infrastruttura**, non un salto film-3D: la proof e' schematica e i numeri combinatori da soli non migliorano la qualita' visibile. Prossimo passo: collegare il catalogo ai layout reali Godot/Blender, applicare ricette selezionate in scena e farle passare dal gate Monitor benchmark Mecha Cat. Nessun merge eseguito; zero spend.
"""
    (OUT / "report.md").write_text(report, encoding="utf-8")
    print(json.dumps(gate, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
