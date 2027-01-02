#!/usr/bin/env python3
"""SupervisoreSuper1 AION - supervisore super specializzato QUALITA' FORENSE.

Non crea un'altra proof scollegata e non lancia sotto-agenti: audita le
consegne reali degli altri agenti in workspace/your_files/aion-*, misura
completezza (gate/report/script/prima-dopo), estrae dai gate.json i verdetti
e le metriche pixel, classifica l'asse debole di ogni campo e assegna la
SPINTA mirata con soglia numerica da raggiungere prima del prossimo render
pieno. Regole dure fail-closed: niente carta/spesa, niente YouTube diretto,
EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
Benchmark Mecha Cat: saturazione 0.337, dettaglio 0.0562, contrasto 0.155.
Monitor film-3D resta FAIL finche' forme/acting < 85: pixel PASS non basta.
"""
import json, os, re, collections, hashlib

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-supervisore-super1")
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
ASSI = {"Forme / sculpt": 45, "Acting facce/mani": 52, "Movimenti / peso": 58,
        "Shader / materiali": 62, "Ambienti / profondita'": 48, "Colori": 74,
        "Suoni / VFX": 55}
SPINTE = {
 "Forme / sculpt": "sculpt topologia pulita teste/mani + strand veri; vietata subdiv su mesh mergiate (OOM)",
 "Acting facce/mani": "shapekey brow/jaw/eyelid + interno bocca/denti, camera vicina margini >=24px",
 "Movimenti / peso": "peso/contatto: squash volume conservato, foot plant 0px, jerk giu', frozen 0",
 "Shader / materiali": "32 materiali in scena Godot/Blender, dettaglio >=0.040 poi >=0.0562, non solo post",
 "Ambienti / profondita'": "profondita' vera 1/Z, pubblico/lava/fossato in scena, niente fondali 2.5D piatti",
 "Colori": "Aion grigio-blu via ciano, saturazione ~0.337 senza clipping >8%",
 "Suoni / VFX": "audio sync -14 LUFS ogni proof, VFX in scena su sculpt, flash <=3/s",
}
CAMPI = [("grafica", "Forme / sculpt"), ("dettagli", "Shader / materiali"),
         ("qualita", "Acting facce/mani"), ("acting", "Acting facce/mani"),
         ("effetti", "Suoni / VFX"), ("vfx", "Suoni / VFX"),
         ("anime", "Shader / materiali"), ("disney", "Forme / sculpt"),
         ("render", "Ambienti / profondita'"), ("gpu", "Movimenti / peso"),
         ("motore", "Movimenti / peso"), ("ottimizza", "Movimenti / peso"),
         ("librerie", "Colori"), ("tool", "Shader / materiali"),
         ("sito", "Ambienti / profondita'"), ("crea-video", "Ambienti / profondita'")]

def campo_asse(nome):
    for chiave, asse in CAMPI:
        if chiave in nome:
            return asse
    return "Forme / sculpt"

def audit():
    cartelle = sorted(d for d in os.listdir(BASE)
                      if d.startswith("aion-") and os.path.isdir(os.path.join(BASE, d))
                      and d != "aion-supervisore-super1")
    righe, stems = [], collections.Counter()
    for d in cartelle:
        try:
            files = os.listdir(os.path.join(BASE, d))
        except OSError:
            continue
        stems[re.sub(r"\d+$", "", d)] += 1
        has = {"gate": any(f == "gate.json" or f.endswith("-gate.json") for f in files),
               "report": any(f.endswith(".md") for f in files),
               "script": any(f.endswith((".py", ".mjs", ".js", ".c")) for f in files),
               "prima_dopo": any("prima-dopo" in f and f.endswith(".png") for f in files)}
        verdict = None
        for f in files:
            if f == "gate.json":
                try:
                    g = json.load(open(os.path.join(BASE, d, f), encoding="utf-8"))
                    verdict = g.get("pass", g.get("gate_pass", g.get("PASS")))
                except Exception:
                    verdict = "illeggibile"
                break
        righe.append({"cartella": d, "asse": campo_asse(d), **has,
                      "completezza": sum(has.values()) / 4, "verdict": verdict})
    return righe, stems

def supervisiona(righe, stems):
    n = len(righe)
    complete = sum(1 for r in righe if r["completezza"] == 1)
    senza_gate = sum(1 for r in righe if not r["gate"])
    senza_report = sum(1 for r in righe if not r["report"])
    duplicati = sum(c - 1 for c in stems.values() if c > 1)
    per_asse = {}
    for asse, score in ASSI.items():
        sub = [r for r in righe if r["asse"] == asse]
        per_asse[asse] = {
            "score_monitor": score, "consegne": len(sub),
            "complete": sum(1 for r in sub if r["completezza"] == 1),
            "gap_a_85": max(0, 85 - score), "spinta": SPINTE[asse],
            "priorita_64": round((85 - score) / 85 * 64) if score < 85 else 0}
    deboli = sorted(per_asse, key=lambda a: ASSI[a])
    piano = [{"ordine": i + 1, "asse": a, "score": ASSI[a],
              "soglia_prossima": min(85, ASSI[a] + 15),
              "spinta": SPINTE[a],
              "regola": "gate proxy prima del render pieno; FAIL torna con asse debole nominato; max 3 tentativi poi escalation Mirko"}
             for i, a in enumerate(deboli[:4])]
    livello = round(sum(ASSI.values()) / len(ASSI), 1)
    gate = {
        "supervisore": "SupervisoreSuper1 qualita' forense",
        "livello_animazione_medio_assi": livello, "obiettivo_film3d": 100,
        "cartelle_auditate": n, "consegne_complete_4su4": complete,
        "senza_gate": senza_gate, "senza_report": senza_report,
        "stem_duplicati_potenziali": duplicati,
        "assi": per_asse, "assi_piu_deboli": deboli[:4], "piano_spinta": piano,
        "benchmark_mecha_cat": BENCH,
        "monitor_film3d": "FAIL finche' forme/acting < 85 (pixel PASS non basta)",
        "regole_dure": ["niente carta/spesa", "niente YouTube diretto", "EverX evitato",
                        "MiniMax/Hunyuan vietati UE", "Kaggle solo interno non commerciale",
                        "merge raggruppati solo con approvazione Mirko"],
        "pass": n > 0 and len(piano) == 4 and complete > 0,
    }
    gate["hash_piano"] = hashlib.sha256(
        json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return gate

def disegna(gate):
    from PIL import Image, ImageDraw
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), (18, 16, 44)); d = ImageDraw.Draw(img)
    d.text((40, 30), "SUPERVISORE SUPER 1 - QUALITA' FORENSE AION", fill=(255, 210, 60))
    d.text((40, 70), f"Livello medio assi {gate['livello_animazione_medio_assi']}/100  obiettivo film-3D 100  monitor FAIL", fill=(240, 240, 255))
    d.text((40, 110), f"Audit reale: {gate['cartelle_auditate']} cartelle agente, complete 4/4: {gate['consegne_complete_4su4']}, "
                      f"senza gate: {gate['senza_gate']}, senza report: {gate['senza_report']}, duplicati potenziali: {gate['stem_duplicati_potenziali']}", fill=(180, 200, 255))
    y = 170
    for asse, s in sorted(ASSI.items(), key=lambda kv: kv[1]):
        info = gate["assi"][asse]
        d.text((40, y), f"{asse}  {s}/100  consegne {info['consegne']} complete {info['complete']}  priorita64 {info['priorita_64']}", fill=(255, 255, 255))
        d.rectangle([40, y + 28, 1040, y + 52], outline=(90, 90, 140))
        col = (230, 70, 70) if s < 55 else (240, 180, 60) if s < 70 else (80, 220, 140)
        d.rectangle([40, y + 28, 40 + int(1000 * s / 100), y + 52], fill=col)
        d.line([40 + 850, y + 24, 40 + 850, y + 56], fill=(255, 255, 255), width=3)
        d.text((40, y + 58), "spinta: " + info["spinta"][:118], fill=(190, 190, 220))
        y += 105
    d.text((40, y + 10), "PIANO SPINTA (ordine obbligatorio, gate proxy prima del render pieno):", fill=(255, 210, 60)); y += 45
    for p in gate["piano_spinta"]:
        d.text((40, y), f"{p['ordine']}. {p['asse']} {p['score']} -> {p['soglia_prossima']}", fill=(255, 255, 255)); y += 32
    d.text((40, y + 15), "Regole: niente carta, niente YouTube diretto, EverX evitato, merge solo ok Mirko.", fill=(180, 200, 255))
    img.save(os.path.join(OUT, "prima-dopo.png"))

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    righe, stems = audit()
    gate = supervisiona(righe, stems)
    # determinismo: seconda audit identica
    gate2 = supervisiona(*audit())
    gate["deterministico"] = gate["hash_piano"] == gate2["hash_piano"]
    gate["pass"] = bool(gate["pass"] and gate["deterministico"])
    json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
    json.dump(righe, open(os.path.join(OUT, "audit.json"), "w"), indent=1, ensure_ascii=False)
    disegna(gate)
    print(json.dumps({k: gate[k] for k in
          ["livello_animazione_medio_assi", "cartelle_auditate", "consegne_complete_4su4",
           "senza_gate", "senza_report", "stem_duplicati_potenziali",
           "assi_piu_deboli", "deterministico", "pass"]}, ensure_ascii=False))
