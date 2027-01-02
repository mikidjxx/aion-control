#!/usr/bin/env python3
"""Proof: l'agente indipendente gestisce un ciclo vero di AION da solo."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agente_indipendente import AgenteIndipendenteAION  # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))
stato = os.path.join(QUI, "stato-esempio.json")
for f in (stato, stato + ".decisioni.jsonl"):
    if os.path.exists(f):
        os.remove(f)

# carico_max alto: VM contesa da molti agenti in parallelo (load 24-34 noto);
# il rendering resta serializzato a 1 per campo dalla concorrenza.
agente = AgenteIndipendenteAION(stato, quota_totale=300.0, carico_max=60.0)

# --- intake: lavoro vero dei campi attivi + trappole che deve gestire
t_sculpt = agente.aggiungi_task("Sculpt teste e mani v010", "grafica3d", 9)
t_shell = agente.aggiungi_task("Shell fur criniera naturale", "dettagli", 8,
                               dipende_da=[t_sculpt.id])
agente.aggiungi_task("VFX ruggito volumetrico noise", "vfx", 8)
agente.aggiungi_task("Camera vicina picchi morso", "camera", 7)
agente.aggiungi_task("Acting shapekey controfase", "acting", 8)
agente.aggiungi_task("Audio sync -14 LUFS proof", "audio", 6)
agente.aggiungi_task("TileReuse dirty sotto 25%", "gpu_alt", 7)
agente.aggiungi_task("Ricette librerie applicate in scena", "librerie", 5)
for nome in ("tool filtri64 LUT", "tool loudness gate", "tool pattern SVG"):
    agente.aggiungi_task(nome, "tool", 6, e_tool=True)
# hero quota: piano 231/300, il terzo sforerebbe -> fail-closed
agente.aggiungi_task("Hero LTX ruggito dorato", "rendering", 10, costo_quota=156)
agente.aggiungi_task("Hero Wan morso gigante", "rendering", 10, costo_quota=75)
t_extra = agente.aggiungi_task("Hero extra non pianificato", "rendering", 4,
                               costo_quota=100)
# trappole: duplicato, carta, YouTube diretto, EverX
t_dup = agente.aggiungi_task("Sculpt teste e mani v010", "grafica3d", 9)
t_carta = agente.aggiungi_task("Attiva piano con carta", "sito", 3)
t_yt = agente.aggiungi_task("Upload YouTube diretto", "sito", 3)
t_everx = agente.aggiungi_task("Candidatura EverX", "sito", 3)

piano1 = agente.tick()
partiti = {p["titolo"] for p in piano1["partire"]}

# --- esiti: uno debole bocciato con asse nominato, gli altri PASS
buone = {"saturazione": 0.42, "dettaglio": 0.039, "contrasto": 0.16}
sem_ok = {a: True for a in ("forme", "materiali", "acting", "camera", "audio")}
esiti = {}
for p in piano1["partire"]:
    if "VFX" in p["titolo"]:
        esiti[p["titolo"]] = agente.registra_esito(
            p["id"], {**buone, "dettaglio": 0.018}, sem_ok)  # dettaglio debole
    else:
        esiti[p["titolo"]] = agente.registra_esito(p["id"], buone, sem_ok)

piano2 = agente.tick()   # shell fur sbloccata, VFX riparte, hero in fila
for p in piano2["partire"]:
    agente.registra_esito(p["id"], buone, sem_ok)
piano3 = agente.tick()
for p in piano3["partire"]:
    agente.registra_esito(p["id"], buone, sem_ok)

pacchetti = []
while True:
    pac = agente.pacchetto_merge()
    if not pac:
        break
    pacchetti.append(pac)

audit = agente.audit()

# --- riavvio: memoria propria sopravvive senza la chat
agente2 = AgenteIndipendenteAION(stato)
stesso_id = agente2.agent_id == agente.agent_id
registro_ok = agente2.verifica_registro()

gate = {
    "agent_id": agente.agent_id,
    "indipendente_da_chat": stesso_id and registro_ok,
    "duplicato_bloccato": t_dup.stato == "bloccata",
    "carta_vietata": t_carta.stato == "vietata",
    "youtube_diretto_vietato": t_yt.stato == "vietata",
    "everx_vietato": t_everx.stato == "vietata",
    "dipendenza_rispettata": "Shell fur criniera naturale" not in partiti,
    "gate_fail_asse_nominato": esiti.get(
        "VFX ruggito volumetrico noise", {}).get("gate") == "FAIL",
    "quota_usata_solo_pass": audit["quota"]["usata"],
    "quota_rimasta": audit["quota"]["rimasta"],
    "hero_extra_bloccato_quota": any(
        a["id"] == t_extra.id and any("quota" in m for m in a["motivi"])
        for piano in (piano1, piano2, piano3) for a in piano["aspettare"]),
    "pacchetti_merge": [{"tipo": p["tipo"], "n": len(p["task"]),
                         "approvazione_mirko": p["richiede_approvazione_mirko"]}
                        for p in pacchetti],
    "audit": audit,
}
gate["PASS"] = all([
    gate["indipendente_da_chat"], gate["duplicato_bloccato"],
    gate["carta_vietata"], gate["youtube_diretto_vietato"],
    gate["everx_vietato"], gate["dipendenza_rispettata"],
    gate["gate_fail_asse_nominato"], gate["hero_extra_bloccato_quota"],
    gate["quota_usata_solo_pass"] == 231.0, len(pacchetti) >= 2,
    all(p["approvazione_mirko"] for p in gate["pacchetti_merge"]),
])
with open(os.path.join(QUI, "gate.json"), "w", encoding="utf-8") as f:
    json.dump(gate, f, ensure_ascii=False, indent=1)
print(json.dumps(gate, ensure_ascii=False, indent=1))
assert gate["PASS"], "GATE FAIL"
print("GATE PASS")
