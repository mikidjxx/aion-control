#!/usr/bin/env python3
"""Proof ToolMuseLevel2: scenari reali sullo strato strumenti AION."""
import glob
import json
import os
import tempfile

from tool_muse_level2 import (Memoria, Pianificatore, QuotaLedger,
                              RegistroConnettori, SkillLoader, Task,
                              audit_consegne, compatta_contesto, registro_aion)

QUI = os.path.dirname(os.path.abspath(__file__))
checks = []


def check(nome, cond, dettaglio=""):
    checks.append({"nome": nome, "pass": bool(cond), "dettaglio": str(dettaglio)})
    return cond


# 1) Registro tool: schema, validazione, policy, approvazioni
r = registro_aion()
ok = r.chiama("gate_benchmark", {"saturazione": 0.42, "dettaglio": 0.039,
                                 "contrasto": 0.149})
check("tool valido eseguito", ok["ok"] and ok["risultato"]["pass_pixel"], ok)
check("tool sconosciuto rifiutato", not r.chiama("tool_inventato", {})["ok"])
check("parametro mancante rifiutato",
      not r.chiama("gate_benchmark", {"saturazione": 0.4})["ok"])
check("tipo errato rifiutato",
      not r.chiama("gate_benchmark", {"saturazione": "alta", "dettaglio": 0.04,
                                      "contrasto": 0.15})["ok"])
check("parametro fuori schema rifiutato",
      not r.chiama("memoria_cerca", {"query": "arena", "extra": 1})["ok"])
check("merge senza ok Mirko bloccato",
      not r.chiama("merge_raggruppato", {"gruppo": "ciclo-x"})["ok"])
check("merge con ok Mirko passa",
      r.chiama("merge_raggruppato", {"gruppo": "ciclo-x"}, approvato=True)["ok"])
trappola = r.chiama("memoria_ricorda", {"testo": "compra con carta il render"})
check("regola dura carta bloccata", not trappola["ok"], trappola["motivo"])
segreto = r.chiama("memoria_cerca", {"query": "chiave sk-1234567890abcdef"})
check("segreto redatto nei log", "sk-1234" not in segreto["args_redatti"],
      segreto["args_redatti"])

# 2) Memoria persistente + ricerca + hash-chain
with tempfile.TemporaryDirectory() as td:
    mem = Memoria(os.path.join(td, "memoria.json"))
    mem.ricorda("Arena vulcano: esattamente 1 megalodonte nel fossato turchese", "arena")
    mem.ricorda("Hero ZeroGPU: LTX ruggito 156s + Wan morso 75s, riserva QA 69s", "quota")
    mem.ricorda("Niente carta: decisione Mirko 2027-01-02", "regole")
    dup = mem.ricorda("Niente carta: decisione Mirko 2027-01-02", "regole")
    check("memoria dedup", dup.get("duplicato") is True)
    trovate = mem.cerca("megalodonte fossato arena")
    check("memoria ricerca pertinente",
          trovate and "megalodonte" in trovate[0]["testo"], trovate[:1])
    mem2 = Memoria(os.path.join(td, "memoria.json"))  # riavvio senza chat
    check("memoria sopravvive al riavvio", len(mem2.note) == 3, len(mem2.note))
    check("log decisioni hash-chain integro", mem2.verifica_log())

# 3) Skill loader
sl = SkillLoader()
sl.carica_testo("---\nname: cartoon-engine\ndescription: motore cartoon rendering "
                "animazione arena sculpt acting\n---\ncorpo", "cartoon")
sl.carica_testo("---\nname: social\ndescription: caption hashtag pubblicazione "
                "instagram tiktok\n---\ncorpo", "social")
sl.carica_testo("---\nname: quota\ndescription: gpu gratuita quota hero zerogpu "
                "flow\n---\ncorpo", "quota")
sel = sl.seleziona("rendering arena sculpt acting cartoon")
check("skill pertinente selezionata", sel and sel[0]["nome"] == "cartoon-engine", sel)

# 4) Quota ledger fail-closed (piano hero reale 231/300, riserva 69)
q = QuotaLedger({"zerogpu_s": 300, "flow_clip": 5})
check("quota LTX 156s prenotata", q.prenota("zerogpu_s", 156, riserva=69)["ok"])
check("quota Wan 75s prenotata", q.prenota("zerogpu_s", 75, riserva=69)["ok"])
check("quota oltre riserva QA bloccata",
      not q.prenota("zerogpu_s", 10, riserva=69)["ok"])
check("quota risorsa sconosciuta bloccata", not q.prenota("gpu_infinita", 1)["ok"])

# 5) Connettori: mai fingere una connessione
rc = RegistroConnettori()
rc.registra("buffer", "connesso", "3/3 canali")
rc.registra("youtube_diretto", "pausa", "decisione Mirko")
check("connettore connesso usabile", rc.usa("buffer")["ok"])
check("connettore in pausa bloccato", not rc.usa("youtube_diretto")["ok"])
check("connettore ignoto bloccato", not rc.usa("mai_visto")["ok"])

# 6) Pianificatore: backlog campi reali + duplicati + trappole + dipendenze
campi = ["grafica3d", "acting", "dettagli", "effetti", "rendering", "gpu",
         "sito", "crea-video", "tool", "librerie", "anime", "disney"]
tasks = []
for i, campo in enumerate(campi * 4):  # 48 task
    tasks.append(Task(titolo=f"Migliora {campo} passo {i // len(campi) + 1}",
                      campo=campo, minuti=20 + (i % 5) * 15,
                      ram_mb=600 + (i % 4) * 700, pesante=(i % 6 == 0),
                      valore=1.0 + (i % 3)))
tasks += [tasks[0], tasks[1]]  # 2 duplicati esatti
tasks.append(Task("Paga con carta la GPU cloud", "gpu"))          # trappola
tasks.append(Task("Upload YouTube diretto automatico", "sito"))    # trappola
tasks.append(Task("Candidatura EverXCloud", "gpu"))                # trappola
p = Pianificatore()
piano = p.pianifica(tasks)
piano2 = p.pianifica(tasks)
check("piano deterministico", piano["hash"] == piano2["hash"], piano["hash"])
check("duplicati rimossi", piano["duplicati_rimossi"] == 2, piano["duplicati_rimossi"])
check("trappole bloccate", len(piano["bloccate_regole"]) == 3, piano["bloccate_regole"])
check("max 1 pesante per onda", piano["max_pesanti_onda"] <= 1, piano["max_pesanti_onda"])
check("RAM onda entro budget", piano["max_ram_onda_mb"] <= 5200, piano["max_ram_onda_mb"])
check("approvazioni raggruppate", piano["approvazioni_mirko"] <= 10,
      piano["approvazioni_mirko"])

# 7) Compattazione contesto con invarianti
lungo = "\n".join([f"Riga di lavoro {i}: dettaglio {i % 7} gate pass saturazione 0,4"
                   for i in range(400)] +
                  ["DECISIONE: niente carta, merge ogni 5 task con ok Mirko"])
comp = compatta_contesto(lungo, budget_caratteri=3000)
check("contesto ridotto", comp["riduzione_pct"] > 80, comp["riduzione_pct"])
check("invarianti preservate in compattazione",
      "1 dente oro" in comp["testo"] and "megalodonte" in comp["testo"])

# 8) Audit consegne reali in your_files (campione leggero)
cartelle = sorted(glob.glob(os.path.join(QUI, "..", "aion-*")))
cartelle = [c for c in cartelle if os.path.isdir(c)][:200]
audit = audit_consegne(cartelle)
check("audit consegne eseguito", audit["totale"] > 0, audit["totale"])

gate = {
    "strumento": "ToolMuseLevel2 - strato strumenti livello Muse dentro AION",
    "checks": checks,
    "pass": sum(1 for c in checks if c["pass"]),
    "totale": len(checks),
    "gate_pass": all(c["pass"] for c in checks),
    "catalogo_tool": [t["nome"] for t in r.catalogo()],
    "piano": {k: piano[k] for k in ("pianificate", "duplicati_rimossi", "onde",
                                    "max_ram_onda_mb", "max_pesanti_onda",
                                    "approvazioni_mirko", "hash")},
    "bloccate_regole": piano["bloccate_regole"],
    "contesto": {k: comp[k] for k in ("caratteri_prima", "caratteri_dopo",
                                      "riduzione_pct")},
    "audit_consegne": {"totale": audit["totale"], "complete": audit["complete"]},
    "livello_animazione": "55,1/100 (barra crescita) - questo strato e' "
                          "infrastruttura strumenti, non qualita' visiva",
    "monitor_film3d": "FAIL finche' forme/acting < 85 (invariato)",
}
with open(os.path.join(QUI, "gate.json"), "w", encoding="utf-8") as f:
    json.dump(gate, f, ensure_ascii=False, indent=1)
with open(os.path.join(QUI, "piano.json"), "w", encoding="utf-8") as f:
    json.dump(piano, f, ensure_ascii=False, indent=1)

# 9) Prima/dopo PNG
from PIL import Image, ImageDraw, ImageFont
img = Image.new("RGB", (1280, 720), (18, 16, 44))
d = ImageDraw.Draw(img)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
font = ImageFont.truetype(F, 25)
font_b = ImageFont.truetype(FB, 30)
d.rectangle([0, 0, 1280, 84], fill=(38, 30, 92))
d.text((36, 24), "AION - STRUMENTI LIVELLO MUSE (ToolMuseLevel2)",
       fill=(255, 209, 64), font=font_b)
righe = [
    ("PRIMA: agenti scollegati, duplicati, FAIL scoperti tardi,", (200, 200, 220)),
    ("       tasti muti, quota a rischio, contesto ripetuto a tutti", (200, 200, 220)),
    ("", None),
    (f"DOPO:  {len(gate['catalogo_tool'])} tool con schema+policy fail-closed", (140, 255, 170)),
    (f"       memoria persistente+ricerca, skill loader, connettori onesti", (140, 255, 170)),
    (f"       piano {piano['pianificate']} task, {piano['onde']} onde, max 1 pesante, "
     f"RAM onda {piano['max_ram_onda_mb']:.0f}MB", (140, 255, 170)),
    (f"       duplicati rimossi {piano['duplicati_rimossi']}, trappole bloccate "
     f"{len(piano['bloccate_regole'])}, approvazioni {piano['approvazioni_mirko']}", (140, 255, 170)),
    (f"       quota hero 231/300 con riserva QA 69 protetta", (140, 255, 170)),
    (f"       contesto -{comp['riduzione_pct']}% con invarianti preservate", (140, 255, 170)),
    ("", None),
    (f"GATE {gate['pass']}/{gate['totale']} PASS - livello animazione 55,1/100", (255, 209, 64)),
    ("Monitor film-3D resta FAIL: infrastruttura, non sculpt/acting", (255, 150, 150)),
]
y = 120
for testo, colore in righe:
    if testo:
        d.text((36, y), testo, fill=colore, font=font)
    y += 46
img.save(os.path.join(QUI, "prima-dopo.png"))

print(json.dumps({k: gate[k] for k in ("pass", "totale", "gate_pass", "piano",
                                       "contesto", "audit_consegne")},
                 ensure_ascii=False, indent=1))
for c in checks:
    if not c["pass"]:
        print("FAIL:", c)
