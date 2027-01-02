#!/usr/bin/env python3
"""Pacchetto camera arena AION: genera spec macchina leggibile per Godot/Blender
e verifica i px apparenti sui frame reali (box soggetti da object-index/maschere).

Uso:
  python3 aion-agente2-camera-verifica-px.py            # genera spec + gate + diagramma top-down
  python3 aion-agente2-camera-verifica-px.py --frame F.png --boxes boxes.json --shot 2
boxes.json: {"aion":[x0,y0,x1,y1], "rivale":[...]} in px del frame; box assente = soggetto non visibile.
Coordinate spec: Blender Z-up, metri, sud = -Y (camera), Aion -X sinistra, rivale +X destra.
Conversione Godot Y-up: (x, y, z)_blender -> (x, z, -y)_godot.
"""
import argparse, json, math, os, sys

YF = os.path.expanduser("~/workspace/your_files")
W, H = 720, 1280
SENSOR_H_MM = 24.0  # coerente con formula shotlist f_px = focale/24*1280

def f_px(focale): return focale / SENSOR_H_MM * H
def px_apparenti(focale, altezza_m, distanza_m): return f_px(focale) * altezza_m / distanza_m
def fov_v_deg(focale): return round(2 * math.degrees(math.atan(SENSOR_H_MM / 2 / focale)), 2)
def godot(p): return [p[0], p[2], -p[1]]
def lerp(a, b, t): return [round(a[i] + (b[i] - a[i]) * t, 3) for i in range(3)]

AION = {"altezza_m": 2.6, "pos_base": [-2.6, 0.0, 0.0], "lato": "sinistra"}
RIVALE = {"altezza_m": 4.2, "pos_base": [2.8, 0.4, 0.0], "lato": "destra"}
# shot: tempo, tipo, focale, distanza dichiarata (per px), unico movimento,
# camera start/end, target start/end, megalodonte, occlusione fg, evento
SHOTS = [
 dict(shot=1, t=[0.0,1.4], tipo="EWS establishing", focale=18, dist=40.0, movimento="dolly-in",
      cam0=[0,-38,14], cam1=[0,-34,12.5], tgt0=[0,0,1.0], tgt1=[0,0,1.0],
      meg="pinna fossato frontale", meg_pos=[-6.5,-13.5,-0.7], fg=0.10, cutaway_sud=True,
      evento="geografia arena/fossato/pubblico, entrambi i combattenti"),
 dict(shot=2, t=[1.4,2.8], tipo="WS scale two-shot", focale=24, dist=14.0, movimento="truck-right 1.2m",
      cam0=[-0.6,-13.8,3.2], cam1=[0.6,-13.8,3.2], tgt0=[0.1,0.2,1.8], tgt1=[0.1,0.2,1.8],
      meg="pinna lontana", meg_pos=[-6.5,-13.5,-0.7], fg=0.06, cutaway_sud=False,
      evento="contrasto scala 2.6 vs 4.2m pari Z, ombre contatto"),
 dict(shot=3, t=[2.8,4.2], tipo="MS morso", focale=65, dist=13.0, movimento="push-in 8%",
      cam0=[-1.6,-12.6,2.6], cam1=None, tgt0=[-2.2,0,1.9], tgt1=[-2.2,0,1.9], push=0.08,
      meg="fuori quadro", meg_pos=[-6.5,-13.5,-0.7], fg=0.16, cutaway_sud=False,
      evento="morso placca rivale, rivale occlude bordo destro"),
 dict(shot=4, t=[4.2,5.8], tipo="MS pubblico+fossato reaction", focale=35, dist=16.0, movimento="pan-right segue pinna",
      cam0=[0,-16,2.0], cam1=[0,-16,2.0], tgt0=[-4,-12,1.0], tgt1=[4,-8,1.5],
      meg="pinna attraversa fg frontale ovest->est", meg_pos=[0,-13.5,-0.7], fg=0.18, cutaway_sud=False,
      evento="reaction pubblico, combattenti in bg"),
 dict(shot=5, t=[5.8,7.4], tipo="MS ruggito Aion", focale=50, dist=10.0, movimento="push-in 10%",
      cam0=[-2.4,-9.7,2.4], cam1=None, tgt0=[-2.6,0,1.7], tgt1=[-2.6,0,1.7], push=0.10,
      meg="fuori quadro", meg_pos=[-6.5,-13.5,-0.7], fg=0.14, cutaway_sud=False,
      evento="ruggito dorato, spalla rivale fg destra"),
 dict(shot=6, t=[7.4,9.0], tipo="MS rivale occhio rosso", focale=50, dist=13.0, movimento="arco 12 gradi lato sud",
      cam0=[0.0,-12.0,3.4], cam1=[2.8,-12.3,3.4], tgt0=[2.8,0.4,3.2], tgt1=[2.8,0.4,3.2],
      meg="fuori quadro", meg_pos=[-6.5,-13.5,-0.7], fg=0.08, cutaway_sud=False,
      evento="occhio rosso, rivale a destra guarda a sinistra"),
 dict(shot=7, t=[9.0,10.6], tipo="WS breach megalodonte", focale=35, dist=24.0, movimento="pan-right tracking",
      cam0=[0,-9,2.2], cam1=[0,-9,2.2], tgt0=[-4,15,1.5], tgt1=[4,15,1.5],
      meg="breach completo fossato lontano ovest->est", meg_pos=[0,15,0.0], fg=0.12, cutaway_sud=False,
      evento="breach unico, sagome pubblico fg, combattenti fuori quadro ai lati"),
 dict(shot=8, t=[10.6,12.0], tipo="EWS pullback vittoria", focale=20, dist=32.0, movimento="dolly-out",
      cam0=[0,-30,9], cam1=[0,-34,10], tgt0=[0,0,1.2], tgt1=[0,0,1.2],
      meg="pinna fossato frontale", meg_pos=[-6.5,-13.5,-0.7], fg=0.10, cutaway_sud=True,
      evento="Aion in piedi sinistra, rivale seduto/dizzy destra"),
]

def build_spec():
    shots = []
    for s in SHOTS:
        cam1 = s["cam1"] if s["cam1"] else lerp(s["cam0"], s["tgt0"], s["push"])
        shots.append({
            "shot": s["shot"], "t_s": s["t"], "durata_s": round(s["t"][1]-s["t"][0], 2),
            "tipo": s["tipo"], "evento": s["evento"],
            "focale_mm_equiv": s["focale"], "fov_verticale_deg": fov_v_deg(s["focale"]),
            "sensor_altezza_mm": SENSOR_H_MM, "fuoco_m": s["dist"],
            "unico_movimento_camera": s["movimento"],
            "camera_blender_start": s["cam0"], "camera_blender_end": cam1,
            "camera_godot_start": godot(s["cam0"]), "camera_godot_end": godot(cam1),
            "target_blender_start": s["tgt0"], "target_blender_end": s["tgt1"],
            "target_godot_start": godot(s["tgt0"]), "target_godot_end": godot(s["tgt1"]),
            "distanza_soggetto_m": s["dist"],
            "px_attesi_720x1280": {
                "aion": round(px_apparenti(s["focale"], 2.6, s["dist"])),
                "rivale": round(px_apparenti(s["focale"], 4.2, s["dist"])),
                "megalodonte_lunghezza_se_in_quadro": round(px_apparenti(s["focale"], 8.5, s["dist"]))},
            "occlusione_foreground_frac": s["fg"],
            "megalodonte": {"count": 1, "lunghezza_m": 8.5, "stato": s["meg"], "pos_blender": s["meg_pos"]},
            "cutaway_tribuna_sud_richiesto": s["cutaway_sud"],
            "testo_in_immagine": False,
        })
    return {
        "pacchetto": "agente2-camera-render-godot-blender", "versione": 2,
        "formato": {"risoluzione": [W, H], "durata_s": 12.0, "shot": 8},
        "coordinate": {"blender": "Z-up, metri, sud=-Y, Aion -X sinistra, rivale +X destra",
                       "godot": "Y-up, (x,z,-y) da Blender, camera guarda -Z"},
        "geometria": {"arena_diametro_m": 42, "piattaforma_r_m": 13, "fossato_r_m": [13, 17],
                      "pubblico_oltre_r_m": 17, "aion": AION, "rivale": RIVALE,
                      "megalodonte_count": 1, "asse": "Aion sinistra -> rivale destra, mai scavalcato"},
        "formula_px": "f_px=focale_mm/24*1280; px=f_px*altezza_m/distanza_m",
        "tolleranza_px_frac": 0.15,
        "correzioni_da_frame_agente1": [
            "Camera fuori arena a bassa quota (0,-24,7.5) 38mm: tribuna/parete sud occlude piattaforma, personaggi 0px misurati. Shot 2-7: camera dentro r<=16; shot 1/8 esterni solo con cutaway tribuna sud o quota alta verificata.",
            "Render 540x960 invece di 720x1280: px attesi scalano x0.75, dichiarare sempre risoluzione nativa.",
            "Shot 7 breach spostato nel fossato lontano (y=+15) con camera interna (0,-9,2.2): distanza 24m reale senza parete in mezzo."],
        "shots": shots,
    }

def gate(spec):
    g = {}
    g["durata_12s"] = abs(sum(s["durata_s"] for s in spec["shots"]) - 12.0) < 0.01
    g["un_movimento_per_shot"] = all(isinstance(s["unico_movimento_camera"], str) and s["unico_movimento_camera"] for s in spec["shots"])
    g["megalodonte_esattamente_1"] = all(s["megalodonte"]["count"] == 1 for s in spec["shots"])
    g["asse_aion_sinistra_rivale_destra"] = AION["pos_base"][0] < 0 < RIVALE["pos_base"][0]
    g["scala_pari_Z_1_615"] = abs(4.2/2.6 - 1.615) < 0.001
    g["camera_esterna_solo_con_cutaway"] = all(
        (math.hypot(c[0], c[1]) <= 17) or s["cutaway_tribuna_sud_richiesto"]
        for s in spec["shots"] for c in (s["camera_blender_start"], s["camera_blender_end"]))
    # audit frame recenti: avvisi non bloccanti ma da dichiarare nel render
    spec["avvisi_audit"] = [
        "Shot 3/5: rivale px attesi 1120/1280 = corpo quasi intero in MS, crop testa/piedi probabile: dichiarare crop voluto o allontanare.",
        "Shot 4: camera (0,-16,2.0) e sopra il fossato (r13-17): pinna fg puo occludere >18% se passa a centro frame, gate occlusione per-frame obbligatorio.",
        "Contact sheet/collage NON sono frame singoli: gate px/asse/megalodonte va applicato a frame singoli con boxes da object-index, mai al collage.",
        "Frame Agente 1 camera esterna bassa: soggetti 0px; qualsiasi camera r>17 senza cutaway dichiarato = bocciato automatico."]
    g["px_formula_coerenti"] = all(
        abs(s["px_attesi_720x1280"]["aion"] - px_apparenti(s["focale_mm_equiv"], 2.6, s["distanza_soggetto_m"])) <= 1
        for s in spec["shots"])
    g["nessun_testo"] = all(not s["testo_in_immagine"] for s in spec["shots"])
    return g

def verifica_frame(spec, frame_path, boxes, shot_n, focale=None, dist=None, res=None):
    """Misura px reali da box soggetti; box assente = 0px (non visibile)."""
    from PIL import Image
    im = Image.open(frame_path); fw, fh = im.size
    if shot_n:
        s = next(x for x in spec["shots"] if x["shot"] == shot_n)
        attesi = dict(s["px_attesi_720x1280"]); focale, dist = s["focale_mm_equiv"], s["distanza_soggetto_m"]
    else:  # frame libero: attesi da focale/distanza dichiarate, scalati alla risoluzione reale
        scala = fh / H
        attesi = {"aion": round(px_apparenti(focale, 2.6, dist) * scala),
                  "rivale": round(px_apparenti(focale, 4.2, dist) * scala)}
    if shot_n and fh != H:
        attesi = {k: round(v * fh / H) for k, v in attesi.items()}
    out = {"frame": os.path.basename(frame_path), "risoluzione": [fw, fh],
           "focale_mm": focale, "distanza_m": dist, "soggetti": {}}
    for nome in ("aion", "rivale"):
        box = boxes.get(nome)
        misurato = int(box[3] - box[1]) if box else 0
        atteso = attesi[nome]
        scost = round((misurato - atteso) / atteso * 100, 1) if atteso else None
        out["soggetti"][nome] = {"px_attesi": atteso, "px_misurati": misurato,
                                 "scostamento_pct": scost,
                                 "visibile": misurato > 0,
                                 "pass_tolleranza_15pct": misurato > 0 and abs(scost) <= 15}
    out["pass"] = all(v["pass_tolleranza_15pct"] for v in out["soggetti"].values())
    return out

def diagramma(spec, path):
    """Top-down senza testo: arena, fossato, soggetti, posizioni camera per shot."""
    from PIL import Image, ImageDraw
    S, C = 720, 360; scala = 7.2  # px per metro, arena r21 -> 151px... allarga
    scala = 8.0
    im = Image.new("RGB", (S, S), (24, 18, 48)); d = ImageDraw.Draw(im)
    def P(x, y): return (C + x * scala, C + y * scala)  # sud (-Y) in alto? ribalta: sud in basso
    def P(x, y): return (C + x * scala, C - y * scala)
    for r, col, wd in [(21, (90,80,140), 3), (17, (60,160,200), 3), (13, (200,170,80), 3)]:
        d.ellipse([C-r*scala, C-r*scala, C+r*scala, C+r*scala], outline=col, width=wd)
    for pos, col, r in [(AION["pos_base"], (80,220,160), 9), (RIVALE["pos_base"], (230,80,60), 13)]:
        x, y = P(pos[0], pos[1]); d.ellipse([x-r, y-r, x+r, y+r], fill=col)
    x, y = P(-6.5, -13.5); d.ellipse([x-16, y-6, x+16, y+6], fill=(120,180,230))
    x, y = P(0, 15); d.ellipse([x-16, y-6, x+16, y+6], outline=(120,180,230), width=3)
    for s in spec["shots"]:
        x, y = P(s["camera_blender_start"][0], s["camera_blender_start"][1])
        col = (255, 90, 90) if s["cutaway_tribuna_sud_richiesto"] else (255, 210, 80)
        d.ellipse([x-6, y-6, x+6, y+6], fill=col)
        tx, ty = P(s["target_blender_start"][0], s["target_blender_start"][1])
        d.line([x, y, tx, ty], fill=(150, 150, 190), width=1)
    im.save(path)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame"); ap.add_argument("--boxes"); ap.add_argument("--shot", type=int)
    ap.add_argument("--focale", type=float); ap.add_argument("--distanza", type=float)
    a = ap.parse_args()
    spec = build_spec(); spec["gates"] = gate(spec)
    with open(f"{YF}/aion-agente2-camera-render-spec.json", "w") as f:
        json.dump(spec, f, indent=1, ensure_ascii=False)
    diagramma(spec, f"{YF}/aion-agente2-camera-topdown.png")
    print("GATES", json.dumps(spec["gates"]), f"{sum(spec['gates'].values())}/{len(spec['gates'])}")
    for s in spec["shots"]:
        print(s["shot"], s["tipo"], s["focale_mm_equiv"], "mm fovV", s["fov_verticale_deg"],
              "cam", s["camera_blender_start"], "->", s["camera_blender_end"],
              "pxA/R", s["px_attesi_720x1280"]["aion"], s["px_attesi_720x1280"]["rivale"],
              "cutaway" if s["cutaway_tribuna_sud_richiesto"] else "interna")
    if a.frame:
        boxes = json.load(open(a.boxes)) if a.boxes else {}
        rep = verifica_frame(spec, a.frame, boxes, a.shot, a.focale, a.distanza)
        print("FRAME", json.dumps(rep, ensure_ascii=False))
        with open(f"{YF}/aion-agente2-camera-verifica-frame.json", "w") as f:
            json.dump(rep, f, indent=1, ensure_ascii=False)
        sys.exit(0 if rep["pass"] else 2)
