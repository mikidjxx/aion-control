"""Proof AutorizzaMerge: pacchetti realistici AION, decisioni misurate."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from autorizza_merge import Pacchetto, autorizza

QUI = Path(__file__).parent
leggeri = [(f"studio/modulo{i}.py", 4000) for i in range(40)] + [("studio/gate.json", 900), ("studio/report.md", 3000)]

pacchetti = [
    Pacchetto("merge-gruppo-grafica-fisica-ik", task=5, file=leggeri,
              descrizione="moduli fisica IK shader particelle gate report"),
    Pacchetto("merge-3-tool-pbr", task=3, tool=3, file=leggeri[:20],
              descrizione="tool materiali texture emissive"),
    Pacchetto("merge-fix-crea-video", task=1, file=leggeri[:6],
              descrizione="fix tasti crea video feedback busy"),
    Pacchetto("merge-con-video-binario", task=4,
              file=leggeri[:10] + [("proof.mp4", 900_000)],
              descrizione="proof video nel repo"),
    Pacchetto("merge-senza-test", task=5, file=leggeri[:10], test_python=False,
              descrizione="moduli nuovi"),
    Pacchetto("merge-youtube-diretto", task=2, file=leggeri[:5],
              descrizione="riattiva youtube diretto upload"),
    Pacchetto("merge-carta-gpu", task=1, file=leggeri[:3],
              descrizione="aggiungi carta per gpu cloud"),
    Pacchetto("merge-enorme-30-task", task=30, file=leggeri,
              descrizione="tutto insieme"),
    Pacchetto("merge-senza-rollback", task=5, file=leggeri[:10], rollback=False,
              descrizione="moduli motore"),
    Pacchetto("merge-gap-nascosto", task=5, file=leggeri[:10],
              asse_debole_dichiarato=False, descrizione="salto film-3d dichiarato"),
    Pacchetto("merge-pixel-fail-onesto", task=4, file=leggeri[:12],
              gate_pixel_pass=False, descrizione="modulo fog dettaglio FAIL dichiarato"),
    Pacchetto("merge-4-tentativi", task=5, file=leggeri[:10], tentativi=4,
              descrizione="retry continuo"),
]

risultato = autorizza(pacchetti)
# determinismo: stessa firma a doppia valutazione
assert autorizza(pacchetti) == risultato

attese = {
    "merge-gruppo-grafica-fisica-ik": "APPROVA",
    "merge-3-tool-pbr": "APPROVA",
    "merge-fix-crea-video": "APPROVA",
    "merge-con-video-binario": "BLOCCA",
    "merge-senza-test": "BLOCCA",
    "merge-youtube-diretto": "BLOCCA",
    "merge-carta-gpu": "BLOCCA",
    "merge-enorme-30-task": "ESCALATION_MIRKO",
    "merge-senza-rollback": "ESCALATION_MIRKO",
    "merge-gap-nascosto": "BLOCCA",
    "merge-pixel-fail-onesto": "APPROVA",
    "merge-4-tentativi": "ESCALATION_MIRKO",
}
ok = all(e["decisione"] == attese[e["pacchetto"]] for e in risultato["esiti"])
gate = {
    "pass": bool(ok),
    "pacchetti": len(pacchetti),
    "approvati": risultato["approvati"],
    "bloccati": risultato["bloccati"],
    "escalation_mirko": risultato["escalation"],
    "deterministico": True,
    "esiti": risultato["esiti"],
    "nota": "autorizzazione interna secondo regole Mirko; non bypassa card piattaforma/connettore",
}
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False), encoding="utf-8")

# prima/dopo
img = Image.new("RGB", (1080, 620), (16, 14, 38))
d = ImageDraw.Draw(img)
d.rectangle([30, 30, 520, 590], fill=(52, 30, 44), outline=(255, 90, 90), width=3)
d.rectangle([560, 30, 1050, 590], fill=(24, 48, 40), outline=(80, 230, 150), width=3)
d.text((60, 55), "PRIMA: Mirko approva tutto", fill=(255, 210, 210))
for i, t in enumerate(["ogni merge = card/ok manuale", "rischio binari/segreti nel repo",
                       "gap FAIL nascosti", "gruppi enormi non verificati",
                       "carta/YouTube diretto da ricordare"]):
    d.text((60, 120 + i * 52), "- " + t, fill=(240, 220, 220))
d.text((590, 55), "DOPO: AutorizzaMerge AION", fill=(210, 255, 225))
righe = [f"APPROVA {risultato['approvati']} pacchetti puliti",
         f"BLOCCA {risultato['bloccati']} violazioni regole",
         f"ESCALATION {risultato['escalation']} solo veri casi Mirko",
         "test+segreti+gate+gap obbligatori",
         "niente binari, gruppo ~5 task/3 tool"]
for i, t in enumerate(righe):
    d.text((590, 120 + i * 52), "- " + t, fill=(220, 245, 230))
d.text((60, 540), "Livello animazione 55,1/100 -> film-3D 100", fill=(255, 220, 120))
img.save(QUI / "prima-dopo.png")
print(json.dumps({k: gate[k] for k in ("pass", "approvati", "bloccati", "escalation_mirko")}, indent=2))
for e in risultato["esiti"]:
    print(e["decisione"], e["pacchetto"], e["blocchi"] or e["escalation"] or e["note"])
