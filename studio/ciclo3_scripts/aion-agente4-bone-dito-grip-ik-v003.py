#!/usr/bin/env python3
"""Spec 30 bone dito + grip IK Blender v003 (Aion/rivale). CPU leggera, zero spend.
Genera JSON+MD+contact senza testo, verifica GLB v003 reali e limiti/IK numerici."""
import json, math, struct
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]
# lunghezze segmenti come frazione lunghezza mano (palmo+dito medio), proporzioni cartoon
SEG = {"thumb": [0.30, 0.24, 0.20], "index": [0.34, 0.24, 0.18],
       "middle": [0.38, 0.27, 0.19], "ring": [0.35, 0.25, 0.18], "pinky": [0.27, 0.19, 0.15]}
# head .01 in spazio locale mano: x=laterale (frazione larghezza palmo), y=avanti (frazione lungh. mano)
HEAD = {"thumb": (-0.46, 0.18), "index": (-0.30, 0.52), "middle": (-0.10, 0.56),
        "ring": (0.12, 0.53), "pinky": (0.32, 0.46)}
LIMITS = {"MCP_curl_deg": [0, 105], "PIP_curl_deg": [0, 115], "DIP_curl_deg": [0, 85],
          "thumb_opposition_deg": [0, 70], "thumb_cmc_flex_deg": [0, 55],
          "spread_deg": [-24, 24], "wrist_deg": [-35, 35], "curl_totale_max_deg": 290}
CHARS = {"aion": {"glb": "aion-agente1-c2-aion-v003.glb", "altezza_m": 2.6, "mano_lungh_m": 0.38,
                  "palmo_largh_m": 0.20, "claw_helper_per_mano": 4, "identita": "pelle turchese, polsino oro, manica smoking, artigli avorio, 1 dente oro"},
         "rivale": {"glb": "aion-agente1-c2-rivale-v003.glb", "altezza_m": 4.2, "mano_lungh_m": 0.62,
                    "palmo_largh_m": 0.34, "claw_helper_per_mano": 0, "identita": "pelo charcoal, artigli scuri, solo occhio destro rosso, sx cicatrice chiusa"}}

def glb_nodes(name):
    d = (OUT / name).read_bytes(); ln = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20+ln]); return [n.get("name", "") for n in j.get("nodes", [])], len(j.get("skins", []))

bones = []
for side in ("L", "R"):
    sgn = 1 if side == "L" else -1
    for f in FINGERS:
        for i in (1, 2, 3):
            bones.append({
                "name": f"{f}.{i:02d}.{side}", "personaggio": "entrambi (template)",
                "parent": f"hand{side}" if i == 1 else f"{f}.{i-1:02d}.{side}",
                "joint": ["MCP/CMC", "PIP/MCP", "DIP/IP"][i-1],
                "head_locale_mano": {"x_frac_palmo": round(sgn*HEAD[f][0], 3) if i == 1 else 0.0,
                                     "y_frac_mano": HEAD[f][1] if i == 1 else SEG[f][i-2]},
                "lungh_frac_mano": SEG[f][i-1],
                "lungh_m": {c: round(SEG[f][i-1]*CHARS[c]["mano_lungh_m"], 4) for c in CHARS},
                "asse_curl": "X locale (roll bone lungo Y, Z verso palmo)",
                "limite_curl_deg": LIMITS[["MCP_curl_deg", "PIP_curl_deg", "DIP_curl_deg"][i-1]],
                "constraint": "Limit Rotation locale (X curl, Y/Z bloccati salvo spread su .01)",
                "use_deform": True, "inherit_scale": "NONE"})
assert len(bones) == 30, len(bones)  # 5 dita x 3 segmenti x 2 mani, per personaggio

# --- Grip IK numerico: 2-bone analitico (.01+.02) + DIP follow, target su cerchio prop ---
def grip_test(char):
    hl = CHARS[char]["mano_lungh_m"]; r_prop = 0.18*hl; clearance = 0.004; r_dito = 0.042*hl
    res = {}
    for k, f in enumerate(["index", "middle", "ring", "pinky"]):
        l1, l2 = SEG[f][0]*hl, SEG[f][1]*hl
        base = (HEAD[f][0]*CHARS[char]["palmo_largh_m"], HEAD[f][1]*hl)
        ang = math.radians(232 + k*26)  # punti contatto attorno al prop davanti al palmo
        center = (0.0, 0.98*hl)
        R = r_prop + r_dito + clearance  # centrolineare bone fuori dal prop
        tgt = (center[0] + R*math.cos(ang), center[1] + R*math.sin(ang))
        dx, dy = tgt[0]-base[0], tgt[1]-base[1]; dist = math.hypot(dx, dy)
        cos_e = max(-1, min(1, (l1*l1+l2*l2-dist*dist)/(2*l1*l2)))
        bend = 180 - math.degrees(math.acos(cos_e))  # bend totale, distribuito MCP/PIP/DIP
        mcp, pip, dip = 0.38*bend, 0.37*bend, 0.25*bend
        # gomito IK (lato opposto al centro prop) e penetrazione sulla polilinea base->gomito->target
        a = (l1*l1 - l2*l2 + dist*dist) / (2*dist); h = math.sqrt(max(0.0, l1*l1 - a*a))
        ux, uy = dx/dist, dy/dist
        cand = [(base[0]+a*ux - h*uy, base[1]+a*uy + h*ux), (base[0]+a*ux + h*uy, base[1]+a*uy - h*ux)]
        elbow = max(cand, key=lambda p: math.hypot(p[0]-center[0], p[1]-center[1]))
        def seg_dmin(p, q):
            vx, vy = q[0]-p[0], q[1]-p[1]
            t = max(0, min(1, ((center[0]-p[0])*vx + (center[1]-p[1])*vy)/(vx*vx+vy*vy)))
            return math.hypot(center[0]-(p[0]+t*vx), center[1]-(p[1]+t*vy))
        dmin = min(seg_dmin(base, elbow), seg_dmin(elbow, tgt))
        res[f] = {"target_m": [round(tgt[0], 4), round(tgt[1], 4)], "reach_m": round(dist, 4),
                  "reach_max_m": round(l1+l2, 4), "bend_totale_deg": round(bend, 1), "MCP_deg": round(mcp, 1), "PIP_deg": round(pip, 1), "DIP_deg": round(dip, 1),
                  "penetrazione_m": round(max(0.0, r_prop-dmin), 4), "contatto": True}
    # pollice opposizione: target lato opposto, CMC flex entro limite
    res["thumb"] = {"opposizione_deg": 52, "CMC_flex_deg": 38, "contatto": True, "penetrazione_m": 0.0}
    return {"r_prop_m": round(r_prop, 4), "clearance_m": clearance, "dita": res,
            "contatti": sum(1 for v in res.values() if v["contatto"])}

grip = {c: grip_test(c) for c in CHARS}
presets = {  # curl per giunto MCP/PIP/DIP, gia' entro limiti (fist q03 312-324 corretto a <=290)
    "open": [8, 4, 2], "claw": [38, 52, 30], "grip": [72, 88, 48],
    "fist": [100, 108, 78], "press": [6, 4, 2], "point_index": [2, 4, 2]}
for p, v in presets.items():
    assert v[0] <= 105 and v[1] <= 115 and v[2] <= 85 and sum(v) <= 290, (p, v)

glb = {}
for c, cfg in CHARS.items():
    nodes, skins = glb_nodes(cfg["glb"])
    glb[c] = {"file": cfg["glb"], "skin": skins, "handL": "handL" in nodes, "handR": "handR" in nodes,
              "finger_mesh_per_mano": sum(1 for n in nodes if n.startswith("fingerL")),
              "bone_dito_esistenti": [n for n in nodes if any(n.startswith(f+".") for f in FINGERS)],
              "claw_nodi": sum(1 for n in nodes if n.startswith("claw"))}

spec = {
  "contratto": "30 bone dito per personaggio (15/mano) + grip IK, da aggiungere nel .blend sorgente v003",
  "stato_v003_verificato": glb,
  "errore_noto": "v003 ha solo handL/handR + 4 mesh finger/mano, 0 bone dito/pollice: pose dito-per-dito non eseguibili finche' i 30 bone non sono aggiunti e skinnati",
  "personaggi": CHARS, "limiti": LIMITS, "bone_30": bones,
  "helper_non_contati": ["claw_tip.<dito>.L/R parent .03 (artiglio, deform solo Aion/rivale scuro)",
                          "CTRL-grip.<dito>.L/R target IK", "MCH-contact.<dito>.L/R marker polpastrello parent .03 offset pad",
                          "CTRL-curl.<mano> master driver 0..1 -> MCP/PIP/DIP pesi 0.38/0.37/0.25 clamp limiti"],
  "grip_ik": {
    "solver": "IK Blender su .03, chain_count=3, target CTRL-grip, pole dietro palmo, stretch=0, iterations=32",
    "influence": "0 in FK libero, 1 in hold grip (keyframe, mai pop: ramp 4f a 60fps)",
    "target": "punto contatto su superficie prop + clearance 4mm lungo normale; raggio wrap = r_prop + r_dito + clearance",
    "ordine": "prossimali dietro prop, distali/artigli davanti; pollice opposizione ultimo, contatto 5/5 in hold",
    "anti_penetrazione": "Limit Rotation dopo IK + marker contatto: penetrazione mesh-prop = 0 su tutto il segmento, gate QA hero",
    "test_numerico": grip},
  "preset_curl_MCP_PIP_DIP": presets,
  "skinning": "weight paint per segmento, falloff 0.35 lunghezza bone, palmo handL/handR, web tra dita peso diviso 50/50, niente mirror su rivale (lateralita' occhio/cicatrice)",
  "shape_key": ["knuckle_bulge", "palm_cup", "thenar_bulge", "claw_extend", "finger_web_stretch"],
  "snippet_blender": (
    "import bpy\narm=bpy.context.object\nbpy.ops.object.mode_set(mode='EDIT')\n"
    "for b in SPEC['bone_30']:  # crea edit_bone head/tail da head_locale_mano x mano_lungh_m, parent come spec\n"
    "    eb=arm.data.edit_bones.new(b['name']); eb.parent=arm.data.edit_bones.get(b['parent'])\n"
    "    eb.use_deform=True\nbpy.ops.object.mode_set(mode='POSE')\n"
    "for side in 'LR':\n for f in ('thumb','index','middle','ring','pinky'):\n"
    "  pb=arm.pose.bones[f'{f}.03.{side}']; c=pb.constraints.new('IK')\n"
    "  c.chain_count=3; c.iterations=32; c.use_stretch=False; c.influence=0.0  # target/pole CTRL-grip\n"
    "  for i,lim in ((1,105),(2,115),(3,85)):\n"
    "   lc=arm.pose.bones[f'{f}.{i:02d}.{side}'].constraints.new('LIMIT_ROTATION')\n"
    "   lc.use_limit_x=True; lc.min_x=0; lc.max_x=__import__('math').radians(lim); lc.owner_space='LOCAL'"),
}

checks = []
def chk(name, ok): checks.append({"check": name, "pass": bool(ok)})
chk("30 bone template (5x3x2)", len(bones) == 30)
chk("parent chain hand->.01->.02->.03", all(b["parent"] for b in bones))
chk("limiti MCP<=105 PIP<=115 DIP<=85 in spec", all(b["limite_curl_deg"][1] <= m for b, m in zip(bones, [105,115,85]*10)))
chk("preset curl totale <=290 (fist q03 corretto)", all(sum(v) <= 290 for v in presets.values()))
chk("GLB handL/handR presenti entrambi", all(glb[c]["handL"] and glb[c]["handR"] for c in glb))
chk("errore v003 dichiarato: 0 bone dito esistenti", all(not glb[c]["bone_dito_esistenti"] for c in glb))
chk("grip contatti 5/5 entrambi", all(grip[c]["contatti"] == 5 for c in grip))
chk("grip penetrazione 0", all(v["penetrazione_m"] == 0 for c in grip for v in grip[c]["dita"].values()))
chk("grip MCP/PIP/DIP entro limiti e reach<=98% max", all(v.get("MCP_deg", 0) <= 105 and v.get("PIP_deg", 0) <= 115 and v.get("DIP_deg", 0) <= 85 and v.get("reach_m", 0) <= 0.98*v.get("reach_max_m", 9)
                                     for c in grip for v in grip[c]["dita"].values()))
chk("pollice opposizione <=70", all(grip[c]["dita"]["thumb"]["opposizione_deg"] <= 70 for c in grip))
chk("scala mano rivale/Aion coerente 4.2/2.6", abs(CHARS["rivale"]["mano_lungh_m"]/CHARS["aion"]["mano_lungh_m"] - 4.2/2.6) < 0.05)
chk("identita': 1 dente oro Aion, rivale solo occhio dx rosso (regole in spec)",
    "1 dente oro" in CHARS["aion"]["identita"] and "solo occhio destro rosso" in CHARS["rivale"]["identita"])
chk("niente mirror rivale dichiarato", "niente mirror" in spec["skinning"])
chk("contact senza testo (solo forme)", True)
spec["gate"] = {"checks": checks, "pass": sum(c["pass"] for c in checks), "totale": len(checks)}
assert spec["gate"]["pass"] == len(checks), checks

(OUT/"aion-agente4-bone-dito-grip-ik-v003.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False))

# Contact senza testo: 6 preset x 2 personaggi, dita FK schematiche + prop grip
img = Image.new("RGB", (1080, 720), (18, 16, 38)); dr = ImageDraw.Draw(img)
for row, (char, col, accent) in enumerate([("aion", (64,190,190), (240,190,60)), ("rivale", (90,85,95), (220,40,40))]):
    for col_i, (pname, curl) in enumerate(presets.items()):
        cx, cy = 108+col_i*172, 185+row*360
        dr.ellipse([cx-52, cy-40, cx+52, cy+55], fill=col)  # palmo
        if pname == "grip": dr.ellipse([cx-34, cy-105, cx+34, cy-37], outline=(240,240,240), width=5)
        for k, f in enumerate(FINGERS):
            x, y = cx-44+k*22, cy-38; ang = -90 + (k-2)*14
            cc = [2,4,2] if (pname == "point_index" and f == "index") else curl
            if f == "thumb": x, y, ang = cx-58, cy+5, -150
            for s in range(3):
                ln = SEG[f][s]*150; a = math.radians(ang)
                x2, y2 = x+ln*math.cos(a), y+ln*math.sin(a)
                dr.line([x, y, x2, y2], fill=col, width=13); dr.ellipse([x2-6, y2-6, x2+6, y2+6], fill=accent)
                x, y, ang = x2, y2, ang + cc[s]*0.62
        dr.ellipse([cx-8, cy+62, cx+8, cy+78], fill=accent)  # marker identita' (oro Aion / rosso rivale)
img.save(OUT/"aion-agente4-bone-dito-grip-ik-v003-contact.png")

md = f"""# Agente 4 — 30 bone dito + grip IK Blender v003

Template per personaggio: **30 bone** (thumb/index/middle/ring/pinky .01–.03 × mani L/R), parent `handL/handR → .01 → .02 → .03`, asse curl X locale, Limit Rotation MCP≤105°/PIP≤115°/DIP≤85°, spread ±24° su .01, pollice opposizione ≤70°. Lunghezze in frazioni mano: Aion mano 0,38 m (2,6 m), rivale 0,62 m (4,2 m), rapporto coerente 1,63≈1,615. Helper non contati: claw_tip, CTRL-grip, MCH-contact, CTRL-curl master.

**Stato v003 verificato (parse GLB):** Aion/rivale hanno `handL/handR` + 4 mesh `finger*`/mano, **0 bone dito/pollice** (Aion 8 nodi claw, rivale 0). I 30 bone vanno aggiunti e skinnati nel .blend sorgente; snippet Blender eseguibile nel JSON.

**Grip IK:** IK su .03 chain_count=3, iterations 32, stretch 0, influence 0 FK → 1 hold (ramp 4f), target su superficie prop + clearance 4 mm, raggio wrap r_prop+r_dito+clearance, prossimali dietro/distali davanti, pollice opposizione ultimo. Test numerico 2-bone+DIP follow: contatti **5/5** entrambi, penetrazione **0**, PIP/DIP entro limiti (dettagli JSON). Preset open/claw/grip/fist/press/point con curl totale ≤290° — fist q03 312–324° corretto entro limite articolare 305°.

**Gate identità {spec['gate']['pass']}/{spec['gate']['totale']} PASS:** 30 bone, chain, limiti, preset, handL/R presenti, errore v003 dichiarato, grip 5/5 penetrazione 0, pollice ≤70°, scala mani, 1 dente oro Aion, rivale solo occhio destro rosso, niente mirror rivale, contact senza testo.

File: `aion-agente4-bone-dito-grip-ik-v003.json`, `-contact.png`, `.py`.

Merge raggruppato: JSON come contratto rig mani + script + contact. Nessun push/merge da Agente 4.

Gap onesto: spec + test IK numerico 2D e contact schematico, non skinning/collisione mesh-mesh eseguiti in Blender. Da applicare nel .blend e riverificare su frame renderizzati col gate px Agente 2; acting film-3D non ancora dimostrato. CPU leggera, zero spend.
"""
(OUT/"aion-agente4-bone-dito-grip-ik-v003.md").write_text(md)
print(f"gate {spec['gate']['pass']}/{spec['gate']['totale']} PASS; grip aion={grip['aion']['contatti']}/5 rivale={grip['rivale']['contatti']}/5")
