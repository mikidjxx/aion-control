"""OttimizzaAgenti7 - agente di supporto che ottimizza gli altri agenti AION.

Aiuta gli agenti invece di sostituirli:
1. Dedup per hash contenuto (lavoro gia' fatto non si rifa').
2. Aiuto mirato: ogni agente debole su un asse (dettaglio/acting/audio...)
   viene accoppiato allo specialista forte su quell'asse, con brief concreto.
3. Serializzazione job pesanti (max 1 render/sculpt) + leggeri in parallelo:
   niente contesa CPU/RAM, niente OOM, chat reattiva.
4. Gate proxy fail-fast: proof debole fermata prima del render pieno,
   con asse debole nominato e aiuto assegnato.
5. Cache risultati per hash + merge raggruppati (1 approvazione Mirko).
6. Regole dure: niente carta, niente YouTube diretto, EverX evitato.
Zero dipendenze, deterministico.
"""
import hashlib, json

SPECIALISTI = {  # asse debole -> agente specialista che aiuta
    "dettaglio": "DettagliGrafica2 (microtexture/rim/AO in scena)",
    "acting": "Qualita2 (rig peso/contatto, camera vicina picchi)",
    "forme": "Grafica3D1 (SDF organico) + DisneyReplica3 sculpt",
    "shader": "GraficaSup2 (shader/materiali/luci) + loader32",
    "audio": "tool pyloudnorm -14 LUFS + cue sheet",
    "camera": "RenderProsp1 (prospettiva 1/Z, margini)",
    "vfx": "Agente3 VFX volumetrico noise-density",
    "velocita": "GPUReplace1 (plate cache + LUT64)",
}
VIETATE = ("carta", "youtube diretto", "everx", "minimax", "kaggle pubblicabile")

def h(t): return hashlib.sha256(json.dumps(t, sort_keys=True).encode()).hexdigest()[:12]

def ottimizza(task, cache=None):
    cache = cache or set()
    piano, visti, aiuti = [], set(), []
    bloccate = duplicati = cache_hit = 0
    for t in task:
        if any(v in t["titolo"].lower() for v in VIETATE):
            bloccate += 1; continue
        chiave = h({"titolo": t["titolo"], "campo": t["campo"]})
        if chiave in visti:
            duplicati += 1; continue
        visti.add(chiave)
        if chiave in cache:
            cache_hit += 1; continue
        # aiuto mirato se asse debole sotto soglia monitor
        if t.get("asse_debole") and t.get("score", 1) < 0.040:
            aiuti.append({"agente": t["agente"], "asse": t["asse_debole"],
                          "aiuto": SPECIALISTI[t["asse_debole"]],
                          "brief": f"applica {SPECIALISTI[t['asse_debole']]} prima del render pieno; gate proxy poi hero"})
            t = {**t, "con_aiuto": True, "score_atteso": min(0.056, t["score"] * 1.8)}
        piano.append(t)
    # scheduling: pesanti seriali, leggeri paralleli (4 lane), priorita' dettaglio
    pesanti = [t for t in piano if t["pesante"]]
    leggeri = [t for t in piano if not t["pesante"]]
    tempo = sum(t["min"] for t in pesanti) + (max((t["min"] for t in leggeri), default=0)
            + sum(t["min"] for t in leggeri) / 4)
    picco_ram = max([t["ram"] for t in pesanti] + [sum(sorted((t["ram"] for t in leggeri), reverse=True)[:4])], default=0)
    return {"piano": piano, "aiuti": aiuti, "bloccate": bloccate, "duplicati": duplicati,
            "cache_hit": cache_hit, "tempo_min": round(tempo, 1), "picco_ram_mb": picco_ram,
            "merge_gruppi": max(1, (len(piano) + 4) // 5)}
