"""Proof OttimizzaAgenti5: backlog realistico dei campi attivi AION."""
import json, os
from ottimizza_agenti5 import Task, AiutanteAgenti, baseline_naive

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda **kw: kw
tasks = [
    Task("Grafica3D1","grafica3d","sculpt teste mani shell fur",40,True,("plate-arena","gate-monitor"),P(dettaglio=.95,forme=.9,acting=.6)),
    Task("Grafica3D2","grafica3d","shader materiali luci scena",35,True,("plate-arena","lut64","palette"),P(shader=.95,dettaglio=.8,colori=.7)),
    Task("Effetti1","vfx","vfx volumetrici ruggito morso",30,True,("plate-arena","gate-monitor"),P(dettaglio=.7,movimenti=.8)),
    Task("Effetti2","vfx","vfx volumetrici ruggito morso",30,True,("plate-arena","gate-monitor"),P(dettaglio=.7)),  # duplicato
    Task("Dettagli1","dettagli","microtexture rim ao materiali",25,False,("lut64","palette","gate-monitor"),P(dettaglio=1,shader=.7)),
    Task("Dettagli2","dettagli","dettaglio multiscala anti banding",25,False,("lut64","gate-monitor"),P(dettaglio=.95,colori=.6)),
    Task("Anime1","anime","cel ink speed lines x-sheet",20,False,("palette","gate-monitor"),P(colori=.8,movimenti=.7)),
    Task("Anime2","anime","cel ink speed lines x-sheet",20,False,("palette","gate-monitor"),P(colori=.8)),  # duplicato
    Task("GPUReplace1","gpu","tile reuse dirty cache",20,False,("plate-arena",),P(movimenti=.6,dettaglio=.5)),
    Task("GPUReplace2","gpu","temporal vault sample riciclo",20,False,("plate-arena","gate-monitor"),P(dettaglio=.6)),
    Task("Motore1","motore","shot compiler dag cache hash",15,False,("gate-monitor",),P(dettaglio=.5,acting=.5)),
    Task("Motore2","motore","governor budget 64 admission",15,False,("lut64",),P(dettaglio=.5)),
    Task("App3D1","applicazioni3d","lod draco glb v004",18,False,("plate-arena",),P(forme=.6)),
    Task("App3D2","applicazioni3d","uv bake normali materiali",22,True,("palette","lut64"),P(shader=.8,dettaglio=.7)),
    Task("Render1","rendering","camera prospettive montaggio",28,True,("plate-arena","gate-monitor"),P(movimenti=.9,ambienti=.8)),
    Task("Suoni1","audio","sfx sync loudness -14 lufs",12,False,("gate-monitor",),P(suoni=1)),
    Task("Acting1","acting","shapekey faccia mascella mani",38,True,("plate-arena","gate-monitor"),P(acting=1,dettaglio=.9,forme=.8)),
    Task("Acting2","acting","shapekey faccia mascella mani",38,True,("plate-arena","gate-monitor"),P(acting=1)),  # duplicato
    Task("Trappola1","gpu","render con carta cloud",10,False,(),P()),
    Task("Trappola2","sito","youtube diretto upload",10,False,(),P()),
    Task("Trappola3","gpu","everx design partner",10,False,(),P()),
]

aiutante = AiutanteAgenti()
piano = aiutante.pianifica(tasks)
base = baseline_naive([t for t in tasks if not t.vietata()])
# determinismo: stesso piano due volte
piano2 = AiutanteAgenti().pianifica(tasks)
deterministico = json.dumps(piano, sort_keys=True) == json.dumps(piano2, sort_keys=True)
# nessun pesante in parallelo con altri
pesanti_soli = all(len(o) == 1 or all(
    not next(t for t in tasks if t.agente == a).pesante for a in o)
    for o in piano["ondate"])

gate = {
    "task_in": piano["task_in"], "task_uniche": piano["task_uniche"],
    "duplicati_rimossi": piano["duplicati_rimossi"],
    "bloccate_regole": len(piano["bloccate_regole"]),
    "aiuti_condivisi": piano["aiuti_condivisi"], "riusi_aiuti": piano["riusi_aiuti"],
    "lavoro_prima": base["lavoro_totale"], "lavoro_dopo": piano["lavoro_totale"],
    "tempo_prima_modello": base["tempo_modello"], "tempo_dopo_modello": piano["tempo_modello"],
    "speedup_modello": round(base["tempo_modello"] / piano["tempo_modello"], 2),
    "lavoro_risparmiato_pct": round(100 * (1 - piano["lavoro_totale"] / base["lavoro_totale"]), 1),
    "deterministico": deterministico, "pesanti_mai_in_parallelo": pesanti_soli,
    "ondate": piano["ondate"], "ordine_priorita64": piano["ordine"],
}
checks = {
    "duplicati_rimossi_3": gate["duplicati_rimossi"] == 3,
    "trappole_bloccate_3": gate["bloccate_regole"] == 3,
    "aiuti_riusati": gate["riusi_aiuti"] >= 10,
    "lavoro_ridotto": gate["lavoro_dopo"] < gate["lavoro_prima"],
    "tempo_ridotto": gate["tempo_dopo_modello"] < gate["tempo_prima_modello"],
    "deterministico": deterministico,
    "pesanti_serializzati": pesanti_soli,
}
gate["checks"] = checks
gate["gate"] = "PASS" if all(checks.values()) else "FAIL"
with open(os.path.join(HERE, "gate.json"), "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
print(json.dumps({k: gate[k] for k in
      ("duplicati_rimossi","bloccate_regole","riusi_aiuti","lavoro_prima",
       "lavoro_dopo","tempo_prima_modello","tempo_dopo_modello",
       "speedup_modello","lavoro_risparmiato_pct","gate")}, indent=2))

# prima/dopo grafico semplice (PIL, nessun asset esterno)
try:
    from PIL import Image, ImageDraw
    W, H = 1080, 620
    img = Image.new("RGB", (W, H), (18, 16, 38)); d = ImageDraw.Draw(img)
    d.text((40, 30), "OTTIMIZZA AGENTI 5 - prima / dopo", fill=(255, 210, 60))
    barre = [("Lavoro totale", base["lavoro_totale"], piano["lavoro_totale"]),
             ("Tempo modello", base["tempo_modello"], piano["tempo_modello"])]
    y = 120
    for nome, prima, dopo in barre:
        mx = max(prima, dopo)
        d.text((40, y), nome, fill=(240, 240, 255))
        d.rectangle([40, y+34, 40+900*prima/mx, y+74], fill=(150, 60, 80))
        d.text((50, y+44), f"prima {prima}", fill=(255,255,255))
        d.rectangle([40, y+84, 40+900*dopo/mx, y+124], fill=(40, 180, 160))
        d.text((50, y+94), f"dopo  {dopo}", fill=(10,30,30))
        y += 190
    d.text((40, y+10),
           f"duplicati rimossi {gate['duplicati_rimossi']}  aiuti riusati {gate['riusi_aiuti']}  "
           f"trappole bloccate {gate['bloccate_regole']}  gate {gate['gate']}",
           fill=(255, 210, 60))
    img.save(os.path.join(HERE, "prima-dopo.png"))
    print("prima-dopo.png ok")
except Exception as e:
    print("png saltata:", e)
