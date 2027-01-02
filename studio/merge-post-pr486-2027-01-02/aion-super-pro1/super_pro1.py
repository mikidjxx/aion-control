#!/usr/bin/env python3
"""SuperPro1 AION - super agente pro che aiuta gli altri agenti verso l'obiettivo.

Obiettivo Mirko: livello animazione 55,1/100 -> 100 FILM-3D (benchmark Mecha Cat),
120 assurdo automatizzato. Monitor film-3D FAIL finche' forme/acting < 85.

Non crea un'altra proof scollegata: aiuta gli agenti esistenti prima/durante/dopo.
Solo stdlib, zero spend, niente carta, niente YouTube diretto, EverX evitato,
MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import dataclass, field, asdict

LIVELLO = 55.1
OBIETTIVO = 100
ASSI = {  # score Monitor/Supervisori, barra crescita
    "forme": 45, "ambienti": 48, "acting": 52, "suoni_vfx": 55,
    "movimenti": 58, "shader": 62, "colori": 74,
}
# Priorita' 64 strati (regola Mirko): somma = 64, pesi sugli assi deboli.
PESI64 = {"forme": 14, "acting": 12, "ambienti": 10, "dettaglio": 10,
          "shader": 6, "movimenti": 6, "suoni_vfx": 4, "colori": 2}
assert sum(PESI64.values()) == 64

# Helper concreto per asse debole: chi aiuta + cosa fare, gia' provato in AION.
HELPER = {
    "forme":    ("Grafica3D1+DisneyReplica3", "sculpt topologia pulita + strand veri in scena Godot/Blender; MAI subdivision su mesh mergiate (OOM)"),
    "ambienti":  ("RenderProsp3/4", "profondita' 1/Z vera, pubblico/lava/fossato in scena, parallasse misurata"),
    "acting":   ("Qualita2+Agente4", "shapekey faccia/mascella + interno bocca/denti, mani grandi, margini >=24px, camera vicina ai picchi"),
    "suoni_vfx":("EffettiSpeciali1/2", "VFX in scena su sculpt (non compositing), audio sync -14 LUFS ogni proof"),
    "movimenti":("ToolGruppoA", "foot IK + easing/spring, jerk basso, frozen 0, peso/contatto ombre"),
    "shader":   ("GraficaSup2+DisneyReplica4", "32 materiali in scena, dettaglio >=0,040 poi 0,056 benchmark, niente post cosmetico"),
    "colori":   ("GraficaSup5+Filtri64", "LUT 64 micro-strati compilata, Aion via ciano, clipping <=8%"),
    "dettaglio":("DettagliGrafica2", "micro-dettaglio in scena prima del post; gate pixel dettaglio >=0,025, benchmark 0,0562"),
    "gpu":      ("GPUReplace1-5+RisorseGPU", "hero ZeroGPU 231/300s + Flow in AION #flow; volume CPU/WebGPU PC; niente carta"),
    "sito":     ("FixCreaVideo1/2/3", "tasti veri feedback immediato, test click, CTA sticky mobile"),
    "tool":     ("ToolCheck/Search/Install", "solo tool applicati in scena con gate; merge ogni 3 tool"),
    "librerie": ("LibrerieExp1/2/3", "ricette valide solo applicate Godot/Blender con gate monitor PASS"),
}
VIETATE = ("carta", "spesa", "pagamento", "youtube diretto", "everx",
           "minimax", "hunyuan", "kaggle pubblicabile", "modal")
INVARIANTI = ("Aion sinistra 2,6m 1 dente oro cravatta oro via ciano; rivale destra 4,2m "
              "scala 1,615 solo occhio destro anatomico rosso; arena O42m 1 megalodonte; "
              "niente testo; frozen 0; audio -14 LUFS; benchmark Mecha Cat sat 0,337 det 0,0562 con 0,155")

@dataclass
class Task:
    id: str; campo: str; titolo: str; minuti: float; ram_mb: float
    pesante: bool = False; tentativi: int = 0; debole: bool = False
    def fingerprint(self) -> str:
        return hashlib.sha256(f"{self.campo}|{self.titolo.strip().lower()}".encode()).hexdigest()[:16]

def asse_debole(campo: str) -> str:
    m = {"grafica3d":"forme","sculpt":"forme","ambienti":"ambienti","acting":"acting",
         "vfx":"suoni_vfx","audio":"suoni_vfx","movimenti":"movimenti","shader":"shader",
         "colori":"colori","dettaglio":"dettaglio","gpu":"gpu","sito":"sito",
         "crea-video":"sito","tool":"tool","librerie":"librerie","rendering":"shader",
         "anime":"dettaglio","disney":"forme","camera":"ambienti"}
    return m.get(campo, "forme")

def help_pack(t: Task) -> dict:
    asse = asse_debole(t.campo)
    chi, cosa = HELPER[asse]
    return {"task": t.id, "asse_debole": asse, "score_asse": ASSI.get(asse),
            "helper": chi, "aiuto": cosa, "invarianti": INVARIANTI,
            "proxy_gate": "proxy al 5% costo prima del render pieno; FAIL torna con asse nominato",
            "retry": "solo segmento bocciato, max 3 poi escalation Mirko",
            "output": "prima/dopo + gate.json + report.md + script (merge raggruppato)"}

def brief_compatto(t: Task) -> str:
    p = help_pack(t)
    return (f"[{t.id} {t.campo}] {t.titolo} | debole:{p['asse_debole']}({p['score_asse']}) "
            f"helper:{p['helper']} -> {p['aiuto']} | {INVARIANTI} | {p['proxy_gate']} | {p['retry']}")

def pianifica(tasks: list[Task], ram_budget=5200, max_pesanti=1, max_leggeri=3) -> dict:
    viste, pianificate, duplicati, bloccate, proxy_stop = {}, [], [], [], []
    for t in tasks:
        if any(v in t.titolo.lower() for v in VIETATE):
            bloccate.append(t.id); continue
        fp = t.fingerprint()
        if fp in viste:
            duplicati.append(t.id); continue  # duplicato diventa helper/cache, mai rifatto
        viste[fp] = t.id
        if t.debole and t.tentativi >= 3:
            proxy_stop.append(t.id); continue  # escalation Mirko, non brucia render pieno
        pianificate.append(t)
    # Priorita': valore/minuto con pesi 64 sugli assi deboli (forme/acting prima).
    def valore(t: Task) -> float:
        asse = asse_debole(t.campo)
        gap = max(0, 85 - ASSI.get(asse, 55))  # distanza da soglia film-3D
        return (PESI64.get(asse, 6) * (1 + gap / 40)) / max(t.minuti, 1)
    pianificate.sort(key=valore, reverse=True)
    # Onde anti-contesa: max 1 pesante + leggeri entro budget RAM (riserva chat).
    onde, corrente, ram, pes = [], [], 0.0, 0
    for t in pianificate:
        costo = t.minuti * 0.75 if t.debole else t.minuti  # helper soccorre: -25% costo
        t2 = Task(t.id, t.campo, t.titolo, round(costo, 1), t.ram_mb, t.pesante, t.tentativi, t.debole)
        if corrente and (ram + t.ram_mb > ram_budget or (t.pesante and pes >= max_pesanti)
                         or len(corrente) >= max_pesanti + max_leggeri):
            onde.append(corrente); corrente, ram, pes = [], 0.0, 0
        corrente.append(t2); ram += t.ram_mb; pes += 1 if t.pesante else 0
    if corrente: onde.append(corrente)
    # Makespan modello dichiarato: onda = max minuti (parallelo limitato), naive = tutto insieme con thrash.
    makespan = sum(max(x.minuti for x in o) for o in onde)
    naive_min = sum(t.minuti for t in tasks)
    ram_naive = sum(t.ram_mb for t in tasks)
    thrash = 3.5 if ram_naive > 7800 else 1.0  # swap oltre RAM fisica VM
    naive_wall = naive_min / 4 * thrash  # 4 vCPU contese
    piano = {"livello": LIVELLO, "obiettivo": OBIETTIVO, "assi": ASSI,
             "pianificate": [t.id for o in onde for t in o],
             "onde": [[t.id for t in o] for o in onde],
             "duplicati_cache": duplicati, "bloccate_regole": bloccate,
             "proxy_escalation": proxy_stop,
             "help_pack": {t.id: help_pack(t) for o in onde for t in o},
             "makespan_min": round(makespan, 1), "naive_wall_min": round(naive_wall, 1),
             "speedup_modello": round(naive_wall / makespan, 2) if makespan else None,
             "ram_picco_onda_mb": max((sum(x.ram_mb for x in o) for o in onde), default=0),
             "ram_naive_mb": ram_naive,
             "pacchetti_merge": math.ceil(len(pianificate) / 5)}
    piano["hash"] = hashlib.sha256(json.dumps(
        {k: piano[k] for k in ("pianificate", "onde", "duplicati_cache", "bloccate_regole")},
        sort_keys=True).encode()).hexdigest()[:16]
    return piano

if __name__ == "__main__":
    print(json.dumps({"livello": LIVELLO, "obiettivo": OBIETTIVO, "assi": ASSI,
                      "pesi64": PESI64}, ensure_ascii=False, indent=2))
