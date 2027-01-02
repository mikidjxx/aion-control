"""Supporto20-7 AION: finire prima e meglio senza duplicare gli agenti.

Modulo originale sola stdlib. Aiuta le attivita esistenti con:
- percorso critico verso livello animazione 55,1 -> 100 film-3D (120 assurdo)
- priorita 64 strati (regola Mirko), dedup fingerprint, regole dure fail-closed
- onde anti-contesa: max 1 job pesante, RAM <= 5200 MB, riserva chat
- help-pack per asse debole, proxy-gate presto, retry solo segmento bocciato
- merge raggruppati ~5 task = 1 approvazione Mirko
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field

LIVELLO = 55.1
OBIETTIVO = 100.0
ASSI = {"forme":45,"ambienti":48,"acting":52,"suoni_vfx":55,"movimenti":58,"shader":62,"colori":74}
PESI64 = {"forme":14,"acting":12,"ambienti":10,"dettaglio":10,"shader":6,"movimenti":6,"suoni_vfx":4,"colori":2}
assert sum(PESI64.values()) == 64
RAM_BUDGET = 5200
VIETATE = ("carta","spesa","youtube diretto","everx","minimax","hunyuan","kaggle pubblicabile")
HELPER = {
 "forme":"sculpt topologia pulita + strand veri; mai subdivision su mesh mergiate (OOM)",
 "ambienti":"profondita 1/Z vera, pubblico/lava/fossato in scena Godot/Blender",
 "acting":"shapekey + interno bocca/denti, camera vicina, margini >=24px, scala 1,615",
 "dettaglio":"dettaglio in scena >=0,040 poi 0,056; niente post cosmetico",
 "shader":"32 materiali PBR in scena, loader Godot/Blender",
 "movimenti":"foot IK, easing/spring, jerk basso, frozen 0",
 "suoni_vfx":"VFX in scena su sculpt, audio sync -14 LUFS ogni proof",
 "colori":"LUT 64 strati via ciano Aion, occhio destro anatomico rivale rosso",
}
INVARIANTI = "Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo"

@dataclass
class Task:
    nome: str
    campo: str
    minuti: float
    ram_mb: int
    pesante: bool = False
    dipendenze: tuple = ()
    tentativi: int = 0
    @property
    def fingerprint(self):
        return hashlib.sha256(f"{self.nome.lower().strip()}|{self.campo}".encode()).hexdigest()[:16]
    @property
    def vietata(self):
        n = self.nome.lower()
        return any(v in n for v in VIETATE)
    @property
    def priorita(self):
        gap = max(0.0, 85.0 - ASSI.get(self.campo, 55))
        return round(PESI64.get(self.campo, 4) * (1 + gap/40.0) / max(self.minuti, 1.0), 6)

def help_pack(t: Task) -> dict:
    return {"task": t.nome, "campo": t.campo, "helper": HELPER.get(t.campo, HELPER["dettaglio"]),
            "invarianti": INVARIANTI, "soglie": "sat>=0,337 dettaglio>=0,025->0,0562 contrasto>=0,155 frozen=0",
            "proxy_gate": "al 5% del costo; FAIL torna con asse debole nominato",
            "retry": "solo segmento bocciato, max 3, poi escalation Mirko"}

def pianifica(tasks):
    """Ritorna piano deterministico a onde. Duplicati=cache, vietate bloccate."""
    visti, coda, duplicati, bloccate, escalation = {}, [], [], [], []
    for t in tasks:
        if t.vietata:
            bloccate.append(t.nome); continue
        if t.tentativi >= 3:
            escalation.append(t.nome); continue
        if t.fingerprint in visti:
            duplicati.append(t.nome); continue
        visti[t.fingerprint] = t; coda.append(t)
    coda.sort(key=lambda t: (-t.priorita, t.nome))
    onde, fatte = [], set()
    restanti = list(coda)
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for t in list(restanti):
            if any(d not in fatte for d in t.dipendenze):
                continue
            if t.pesante and pesanti >= 1:
                continue
            if ram + t.ram_mb > RAM_BUDGET:
                continue
            onda.append(t); ram += t.ram_mb; pesanti += int(t.pesante)
            restanti.remove(t)
            if len(onda) >= 4:
                break
        if not onda:  # dipendenza fantasma: sblocca il primo per non stallare
            onda = [restanti.pop(0)]; ram = onda[0].ram_mb; pesanti = int(onda[0].pesante)
        for t in onda:
            fatte.add(t.nome)
        onde.append({"task":[t.nome for t in onda], "ram_mb":ram, "pesanti":pesanti,
                     "minuti":round(max(t.minuti for t in onda),1)})
    piano = {"livello":LIVELLO,"obiettivo":OBIETTIVO,"onde":onde,
             "pianificate":sum(len(o["task"]) for o in onde),
             "duplicati_cache":duplicati,"bloccate_regole":bloccate,"escalation_mirko":escalation,
             "help_pack":[help_pack(t) for t in coda],
             "ram_max_onda":max((o["ram_mb"] for o in onde), default=0),
             "minuti_piano":round(sum(o["minuti"] for o in onde),1),
             "gruppi_merge":(sum(len(o["task"]) for o in onde)+4)//5}
    piano["hash"] = hashlib.sha256(json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]
    return piano
