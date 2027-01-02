#!/usr/bin/env python3
"""Completamento16-30 AION: chiude il gap qualita' 58.6 -> >=64 (modello) senza duplicare moduli.

Regola madre (lezione Mirko "sono gli stessi di prima"): niente nuovi moduli separati.
I 15 slot 16..30 completano/fondono cio' che esiste gia' (sculpt, acting, IK/fisica,
PBR/texture, shader, particelle, fog, SSR, post, AAA GitHub) in UNA proof unica,
poi Monitor ri-punteggia: la barra sale solo con score reali, mai col modello.
Zero spend, niente carta, YouTube diretto in pausa, EverX evitato,
MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile. Nessun sotto-agente, nessun merge.
"""
import hashlib, json
from pathlib import Path

ROOT = Path.home() / "workspace/your_files"
OUT = ROOT / "aion-completamento16-30"
TARGET = 64.0
RAM_MAX_MB = 5200

# Score reali fusione unica 2027-01-02 (barra-gate.json): livello pesato 58.6
ASSI = [  # nome, score ora, peso, target completamento (modello, da ri-punteggiare)
    ("Forme / sculpt",        45, 20, 60),
    ("Acting facce/mani",     52, 20, 64),
    ("Movimenti / peso",      64, 15, 68),
    ("Shader / materiali",    68, 15, 70),
    ("Ambienti / profondita", 56, 10, 64),
    ("Colori",                76, 10, 76),
    ("Suoni / VFX",           62, 10, 66),
]

def livello(assi, idx):
    return round(sum(a[idx] * a[2] for a in assi) / sum(a[2] for a in assi), 1)

# 15 slot di completamento (16..30): ognuno chiude/fonde, nessuno apre moduli nuovi.
# slot, asse, azione di completamento, peso_ram_mb, pesante, dipende_da
SLOT = [
    (16, "Forme / sculpt", "Sculpt teste/mani su GLB v004 + strand criniera/pelo in scena (mai subdivision mesh mergiate=OOM)", 4200, True, []),
    (17, "Forme / sculpt", "Interno bocca/denti + 1 dente oro leggibile camera vicina, margini >=24px", 1800, False, [16]),
    (18, "Acting facce/mani", "Shapekey brow/jaw/eyelid + blink solo occhio destro rosso rivale, beat ruggito/morso", 1600, False, [16]),
    (19, "Acting facce/mani", "Mani grandi acting dito-per-dito sul rig, grip spalla rivale IK", 1500, False, [16]),
    (20, "Movimenti / peso", "Fisica Pymunk + IK foot-plant sul rig GLB: slide 0, penetrazione 0, recoil peso", 1700, False, [19]),
    (21, "Movimenti / peso", "Cloth cravatta/criniera secondari + anticipazione/overshoot/settle sui beat", 1400, False, [20]),
    (22, "Shader / materiali", "PBR/texture tileable + emissive maps su corpi veri Godot/Blender (non sfere lookdev)", 2600, True, [16]),
    (23, "Ambienti / profondita", "Shader ambienti + Terrain3D/procedural geometry arena Ø42m, pubblico instanziato", 2400, True, []),
    (24, "Ambienti / profondita", "Volumetric fog/luci + SSR su depth reale, 1 megalodonte, fossato turchese", 1500, False, [23]),
    (25, "Suoni / VFX", "Particelle/Effekseer-style occluse da depth + audio sync -14 LUFS sui beat", 1300, False, [18]),
    (26, "Colori", "Palette colori + post 64 strati dosato su benchmark (sat/dettaglio/contrasto, clipping <8%)", 900, False, [22, 24]),
    (27, "Forme / sculpt", "Angolazioni/inquadrature/prospettive: camera vicina picchi, soggetti 25-60% quadro", 800, False, [18]),
    (28, "Acting facce/mani", "Recast/crowd pubblico + Jolt-style ragdoll KO rivale (meccanismi, licenze verificate)", 1600, False, [20, 23]),
    (29, "Shader / materiali", "Voxel/dettagli arena + gate pixel dettaglio >=0.040 in scena (non solo post)", 1900, False, [23]),
    (30, "Suoni / VFX", "FUSIONE proof unica finale + Monitor ri-punteggio + barra aggiornata + pacchetto merge ~5 task", 3000, True, [17, 21, 25, 26, 27, 28, 29]),
]

VIETATE = ["carta", "spesa", "youtube diretto", "everx", "minimax", "hunyuan", "kaggle pubblicabile"]

def audit_cartelle():
    """Audit reale: cartelle agente complete 4/4 (gate+report+script+prima/dopo)."""
    tot = complete = 0
    incomplete = []
    for p in sorted(ROOT.glob("aion-*")):
        if not p.is_dir() or p == OUT:
            continue
        tot += 1
        nomi = [f.name.lower() for f in p.iterdir() if f.is_file()]
        ok = (any("gate" in n and n.endswith(".json") for n in nomi)
              and any(n.endswith(".md") for n in nomi)
              and any(n.endswith((".py", ".mjs", ".js")) for n in nomi)
              and any("prima-dopo" in n or "prima_dopo" in n for n in nomi))
        if ok:
            complete += 1
        else:
            incomplete.append(p.name)
    return tot, complete, incomplete

def onde(slot):
    """Onde anti-contesa: max 1 pesante/onda, RAM <=5200MB, dipendenze rispettate."""
    fatti, restanti, piano = set(), list(slot), []
    while restanti:
        onda, ram, pesanti = [], 0, 0
        for s in list(restanti):
            if not all(d in fatti for d in s[5]):
                continue
            if ram + s[3] > RAM_MAX_MB or (s[4] and pesanti >= 1):
                continue
            onda.append(s); ram += s[3]; pesanti += int(s[4]); restanti.remove(s)
        if not onda:
            raise RuntimeError("deadlock dipendenze/RAM")
        piano.append({"onda": len(piano) + 1, "slot": [s[0] for s in onda],
                      "ram_mb": ram, "pesanti": pesanti})
        fatti.update(s[0] for s in onda)
    return piano

def main():
    ora, target = livello(ASSI, 1), livello(ASSI, 3)
    tot, complete, incomplete = audit_cartelle()
    piano = onde(SLOT)
    # dedup fingerprint + regole dure fail-closed
    fp = [hashlib.sha256(s[2].encode()).hexdigest()[:12] for s in SLOT]
    vietate = [s[0] for s in SLOT if any(v in s[2].lower() for v in VIETATE)]
    assi_coperti = sorted({s[1] for s in SLOT})
    gate = {
        "agente": "Completamento16-30",
        "livello_ora_reale": ora,
        "livello_target_modello": target,
        "target_minimo": TARGET,
        "target_raggiunto_nel_modello": target >= TARGET,
        "barra_sale_solo_con_monitor_reale": True,
        "monitor_film3d": "FAIL finche forme/acting < 85",
        "assi": {a[0]: {"ora": a[1], "peso": a[2], "target_modello": a[3]} for a in ASSI},
        "slot": [{"slot": s[0], "asse": s[1], "azione": s[2], "ram_mb": s[3],
                  "pesante": s[4], "dipende_da": s[5]} for s in SLOT],
        "onde": piano,
        "audit_cartelle": {"totali": tot, "complete_4su4": complete,
                           "incomplete": len(incomplete),
                           "esempi_incomplete": incomplete[:10]},
        "dedup_unici": len(set(fp)) == len(fp),
        "vietate_bloccate": vietate,
        "assi_coperti": assi_coperti,
        "invarianti": "Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio destro rosso; 1 megalodonte; niente testo",
        "zero_spend": True, "merge": "nessuno, pacchetto raggruppato con approvazione Mirko",
    }
    checks = {
        "livello_ora_58.6": ora == 58.6,
        "target_modello>=64": target >= TARGET,
        "15_slot_16_30": [s[0] for s in SLOT] == list(range(16, 31)),
        "onde_ram_ok": all(o["ram_mb"] <= RAM_MAX_MB and o["pesanti"] <= 1 for o in piano),
        "dedup_ok": gate["dedup_unici"],
        "nessuna_vietata": not vietate,
        "colli_bottiglia_coperti": all(a in assi_coperti for a in
                                       ("Forme / sculpt", "Acting facce/mani", "Ambienti / profondita")),
        "fusione_finale_ultima": piano[-1]["slot"] == [30],
    }
    gate["checks"] = checks
    gate["pass"] = all(checks.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (OUT / "piano.json").write_text(json.dumps(
        {"onde": piano, "slot": gate["slot"]}, indent=2, ensure_ascii=False))
    print(json.dumps({k: gate[k] for k in
          ("livello_ora_reale", "livello_target_modello", "pass", "checks")}, indent=2))
    print(f"cartelle {tot} complete {complete} incomplete {len(incomplete)} onde {len(piano)}")
    return gate

if __name__ == "__main__":
    main()
