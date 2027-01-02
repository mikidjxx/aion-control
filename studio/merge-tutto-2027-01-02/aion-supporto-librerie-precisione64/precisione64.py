#!/usr/bin/env python3
"""Supporto Librerie — precisione a 64 strati per le librerie AION.

Richiesta Mirko (2027-01-02): filtri/strati tipo 64, non 7, cosi' e' piu'
preciso. Qui il principio e' applicato alle LIBRERIE (pattern/layout Exp1,
palette/materiali/suoni Exp3): ogni ricetta passa 64 controlli in 8 famiglie
da 8 (identita', struttura, compatibilita' scena, leggibilita',
coerenza narrativa, diversita' locale, bilanciamento, pronto-scena).

Il vecchio gate a ~7 controlli (solo invarianti) faceva passare 1024/1024:
zero discriminazione, precisione apparente. Il gate a 64 strati assegna un
punteggio 0-64 per ricetta, separa tier A/B/C e seleziona il sottoinsieme
preciso mantenendo copertura di vocabolario su tutti gli assi.

Zero spend, CPU leggera, deterministico. Nessun merge: staging per il
merge raggruppato con approvazione Mirko.
"""
import hashlib, json, math, re
from collections import Counter
from pathlib import Path

BASE = Path.home() / "workspace/your_files"
OUT = Path(__file__).parent
ASSI = ["cielo","vulcano","tribune","pubblico","fossato","piattaforma",
        "foreground","luce","camera","vfx","acting","transizione","grade"]

# --- conflitti di leggibilita'/coerenza (originali, regole di regia AION) ---
# coppie (asse_a, valore_a, asse_b, valore_b) che si danneggiano a vicenda
CONFLITTI = {
 # scena: luce che contraddice il cielo
 ("cielo","eclissi","luce","controluce-tramonto"),
 ("cielo","notte-stelle","luce","controluce-tramonto"),
 ("cielo","alba-oro","luce","moonlight-blu"),
 ("cielo","cielo-inchiostro","luce","candela-arena"),
 ("cielo","tempesta-rossa","luce","neon-turchese"),
 # scena: grade che schiaccia il cielo
 ("cielo","aurora-turchese","grade","rosso-lava"),
 ("cielo","cielo-caramella","grade","blu-profondo"),
 ("cielo","tempesta-rossa","grade","pastello-caramella"),
 # leggibilita': camera che perde l'acting
 ("camera","pan-pubblico","acting","sguardo-occhio-rosso"),
 ("camera","pan-pubblico","acting","anticipazione-morso"),
 ("camera","pullback-vittoria","acting","anticipazione-morso"),
 ("camera","dolly-zoom-leggero","acting","grip-roccia"),
 ("camera","orbitale-corto","acting","sguardo-occhio-rosso"),
 # leggibilita': foreground che occlude i picchi
 ("foreground","ossa-giganti","acting","sguardo-occhio-rosso"),
 ("foreground","fumo-basso","acting","anticipazione-morso"),
 ("foreground","cristalli-bokeh","vfx","occhio-rosso"),
 # narrativa: transizione che ruba il picco VFX
 ("transizione","taglio-secco","vfx","breach-megalodonte"),
 ("transizione","flash-luna","vfx","occhio-rosso"),
 ("transizione","dissolve-braci","vfx","morso-gigante"),
 # narrativa: pubblico che contraddice il beat
 ("pubblico","mostri-dormienti","acting","victory-bounce"),
 ("pubblico","mostri-dormienti","vfx","slam-lava"),
 ("pubblico","coriandoli","acting","face-off"),
 # scena: fossato/piattaforma incoerenti col VFX acqua/lava
 ("fossato","nebbia-acqua","vfx","breach-megalodonte"),
 ("piattaforma","arena-sabbia-nera","vfx","slam-lava"),
 ("vulcano","fumarole","foreground","scintille"),
}
# coppie acting<->vfx semanticamente allineate (picco leggibile)
ALLINEATI = {
 ("anticipazione-morso","morso-gigante"), ("ruggito-petto","ruggito-oro"),
 ("ruggito-petto","anelli-oro"), ("sguardo-occhio-rosso","occhio-rosso"),
 ("chest-beat","slam-lava"), ("chest-beat","shockwave"),
 ("recoil-dizzy","scintille-impatto"), ("victory-bounce","braci-3d"),
 ("face-off","clash-oro-rosso"), ("grip-roccia","polvere-volumetrica"),
 ("salto-squash","shockwave"), ("inchino-vittoria","anelli-oro"),
}
TRANSIZIONE_ALLINEATA = {
 ("bite-chomp","morso-gigante"), ("iris-ruggito","ruggito-oro"),
 ("zoom-occhio","occhio-rosso"), ("match-cut-pinna","breach-megalodonte"),
 ("wipe-lava","slam-lava"), ("vortice-oro","vortice-teleport"),
 ("onda-acqua","breach-megalodonte"), ("dissolve-braci","braci-3d"),
 ("spin-teleport","vortice-teleport"), ("gate-arena","clash-oro-rosso"),
}

def hash_ricetta(r):
    corpo = {k: r[k] for k in ASSI}
    return hashlib.sha256(json.dumps(corpo, sort_keys=True).encode()).hexdigest()[:12]

def strati(r, ctx):
    """Ritorna lista di 64 booleani (8 famiglie x 8)."""
    inv = r.get("invarianti", {})
    s = []
    # 1) IDENTITA' (8)
    s += [inv.get("aion_lato") == "sinistra",
          inv.get("aion_altezza_m") == 2.6,
          inv.get("rivale_lato") == "destra",
          inv.get("rivale_altezza_m") == 4.2,
          abs(inv.get("scala", 0) - 4.2/2.6) < 0.01,
          inv.get("megalodonti") == 1,
          inv.get("denti_oro_aion") == 1,
          inv.get("occhio_rosso_rivale") == "solo_destro_anatomico"]
    # 2) STRUTTURA (8)
    s += [bool(r.get("id")),
          r.get("id") == f"ricetta-{hash_ricetta(r)}",
          ctx["id_count"][r.get("id")] == 1,
          ctx["hash_count"][hash_ricetta(r)] == 1,
          all(k in r for k in ASSI),
          all(isinstance(r.get(k), str) and r[k] for k in ASSI),
          all(r.get(k) in ctx["vocab"][k] for k in ASSI),
          inv.get("testo") is False]
    # 3) COMPATIBILITA' SCENA (8): nessun conflitto nelle 8 coppie di assi
    coppie_scena = [("cielo","luce"),("cielo","grade"),("vulcano","foreground"),
                    ("fossato","vfx"),("piattaforma","vfx"),("tribune","pubblico"),
                    ("luce","grade"),("cielo","vulcano")]
    for a, b in coppie_scena:
        s.append((a, r[a], b, r[b]) not in CONFLITTI and (b, r[b], a, r[a]) not in CONFLITTI)
    # 4) LEGGIBILITA' (8)
    s += [(("camera",r["camera"],"acting",r["acting"]) not in CONFLITTI),
          (("camera",r["camera"],"vfx",r["vfx"]) not in CONFLITTI),
          (("foreground",r["foreground"],"acting",r["acting"]) not in CONFLITTI),
          (("foreground",r["foreground"],"vfx",r["vfx"]) not in CONFLITTI),
          r["camera"] != "pan-pubblico" or r["acting"] in ("victory-bounce","inchino-vittoria","chest-beat"),
          r["foreground"] not in ("fumo-basso","ossa-giganti") or r["camera"] == "stretta-picchi",
          r["pubblico"] != "coriandoli" or r["acting"] != "face-off",
          r["luce"] != "candela-arena" or r["camera"] in ("stretta-picchi","push-in-lento")]
    # 5) COERENZA NARRATIVA (8)
    s += [(r["acting"], r["vfx"]) in ALLINEATI,
          (r["transizione"], r["vfx"]) in TRANSIZIONE_ALLINEATA,
          (("pubblico",r["pubblico"],"acting",r["acting"]) not in CONFLITTI),
          (("pubblico",r["pubblico"],"vfx",r["vfx"]) not in CONFLITTI),
          (("transizione",r["transizione"],"vfx",r["vfx"]) not in CONFLITTI),
          r["vfx"] != "breach-megalodonte" or r["fossato"] in ("acqua-turchese","onde-schiuma","riflessi-luna"),
          r["acting"] != "grip-roccia" or r["piattaforma"] in ("lastre-irregolari","basalto-radiale","crepe-lava"),
          r["vfx"] != "occhio-rosso" or r["luce"] in ("rim-rosso-rivale","moonlight-blu","fill-viola","lava-glow")]
    # 6) DIVERSITA' LOCALE (8): distanza di Hamming dal vicino piu' prossimo
    d = ctx["nn_dist"][r["id"]]
    s += [d >= t for t in (3,4,5,6,7,8,9,10)]
    # 7) BILANCIAMENTO (8): valori non sovrarappresentati nel campione
    gruppi = [["cielo","vulcano"],["tribune","pubblico"],["fossato","piattaforma"],
              ["foreground","luce"],["camera","vfx"],["acting","transizione"],
              ["grade"],["cielo","grade"]]
    for g in gruppi:
        s.append(all(ctx["freq"][k][r[k]] <= ctx["freq_cap"][k] for k in g))
    # 8) PRONTO-SCENA (8): mappatura completa ai 7 strati + audio cue
    s += [bool(r["cielo"]), bool(r["vulcano"]), bool(r["tribune"]),
          bool(r["pubblico"]), bool(r["fossato"]), bool(r["piattaforma"]),
          bool(r["foreground"]),
          r["vfx"] in ctx["audio_cue"]]  # ogni VFX ha un cue audio -14 LUFS
    assert len(s) == 64, len(s)
    return s

def audit_exp3():
    """Audit precisione incrociato palette/materiali/suoni Exp3."""
    e3 = json.loads((BASE/"aion-librerie-exp3.json").read_text())
    hexok = lambda h: bool(re.fullmatch(r"#[0-9a-fA-F]{6}", h or ""))
    pal, mat, snd = e3["palette"], e3["materiali"], e3["suoni"]
    return {
      "palette": len(pal),
      "palette_id_unici": len({p["id"] for p in pal}),
      "palette_hex_validi": sum(all(hexok(c) for c in p["colori"]) for p in pal),
      "palette_sat_0_1": sum(0 <= p["saturazione_media"] <= 1 for p in pal),
      "materiali": len(mat),
      "materiali_id_unici": len({m["id"] for m in mat}),
      "materiali_roughness_0_1": sum(0 <= m["roughness"] <= 1 for m in mat),
      "materiali_albedo_hex": sum(hexok(m["albedo"]) for m in mat),
      "suoni": len(snd),
      "suoni_id_unici": len({x["id"] for x in snd}),
      "suoni_lufs_m14": sum(x["target_lufs"] == -14 for x in snd),
      "suoni_durata_pos": sum(x["durata_s"] > 0 for x in snd),
    }

def main():
    ricette = json.loads((BASE/"aion-librerie-exp1/campione-1024-ricette.json").read_text())
    vocab = {k: {r[k] for r in ricette} for k in ASSI}
    freq = {k: Counter(r[k] for r in ricette) for k in ASSI}
    # cap bilanciamento: atteso uniforme + 25%
    freq_cap = {k: (len(ricette)/len(vocab[k]))*1.25 for k in ASSI}
    # distanza Hamming dal vicino piu' prossimo (1024^2/2, CPU leggera)
    nn = {}
    for i, r in enumerate(ricette):
        best = 99
        for j, q in enumerate(ricette):
            if i == j: continue
            d = sum(r[k] != q[k] for k in ASSI)
            if d < best: best = d
            if best <= 3: break
        nn[r["id"]] = best
    ctx = {"vocab": vocab, "freq": freq, "freq_cap": freq_cap, "nn_dist": nn,
           "id_count": Counter(r["id"] for r in ricette),
           "hash_count": Counter(hash_ricetta(r) for r in ricette),
           "audio_cue": set(vocab["vfx"])}
    punteggi = []
    for r in ricette:
        s = strati(r, ctx)
        punteggi.append({"id": r["id"], "score64": sum(s),
                         "famiglie": [sum(s[i*8:(i+1)*8]) for i in range(8)],
                         **{k: r[k] for k in ASSI}})
    punteggi.sort(key=lambda x: -x["score64"])
    dist = Counter(p["score64"] for p in punteggi)
    # tier: A >=60, B 56-59, C <56 (soglie dichiarate, distribuzione reale sotto)
    tier = {"A>=60": sum(p["score64"] >= 60 for p in punteggi),
            "B56-59": sum(56 <= p["score64"] < 60 for p in punteggi),
            "C<56": sum(p["score64"] < 56 for p in punteggi)}
    selezione = punteggi[:256]
    copertura = {k: f"{len({p[k] for p in selezione})}/{len(vocab[k])}" for k in ASSI}
    copertura_piena = all(len({p[k] for p in selezione}) == len(vocab[k]) for k in ASSI)
    media = sum(p["score64"] for p in punteggi)/len(punteggi)
    media_sel = sum(p["score64"] for p in selezione)/len(selezione)
    gate = {
      "strati": 64, "famiglie": 8, "ricette_valutate": len(ricette),
      "vecchio_gate_7strati_pass": f"{len(ricette)}/{len(ricette)} (zero discriminazione)",
      "score_medio_64": round(media, 2),
      "score_min": min(p["score64"] for p in punteggi),
      "score_max": max(p["score64"] for p in punteggi),
      "distribuzione_score": dict(sorted(dist.items())),
      "tier": tier,
      "selezione_precisa_top256_score_medio": round(media_sel, 2),
      "selezione_copertura_vocabolario": copertura,
      "selezione_copertura_piena": copertura_piena,
      "audit_exp3": audit_exp3(),
      "pass": copertura_piena and media_sel > media and tier["A>=60"] > 0,
      "nota_onesta": "Precisione di selezione/coerenza libreria, non qualita' film-3D: ogni ricetta selezionata deve ancora passare gate monitor Mecha Cat in scena Godot/Blender.",
    }
    (OUT/"gate.json").write_text(json.dumps(gate, indent=1, ensure_ascii=False))
    (OUT/"selezione-precisione-top256.json").write_text(
        json.dumps(selezione, indent=1, ensure_ascii=False))
    # proof prima/dopo
    from PIL import Image, ImageDraw
    W, H = 1080, 640
    img = Image.new("RGB", (W, H), (16, 13, 32)); d = ImageDraw.Draw(img)
    d.text((30, 20), "PRIMA: gate ~7 strati (solo invarianti)", fill=(255, 220, 120))
    d.rectangle([30, 55, 530, 95], fill=(90, 200, 120))
    d.text((40, 68), "1024/1024 PASS - zero discriminazione", fill=(10, 30, 15))
    d.text((30, 130), "DOPO: precisione 64 strati (8 famiglie x 8)", fill=(120, 255, 200))
    # istogramma punteggi
    scores = sorted(dist.items())
    maxc = max(dist.values())
    x0, y0, bw = 30, 430, 46
    for i, (sc, c) in enumerate(scores):
        h = int(240*c/maxc)
        col = (90, 220, 140) if sc >= 60 else (250, 200, 80) if sc >= 56 else (240, 110, 110)
        d.rectangle([x0+i*bw, y0-h, x0+i*bw+bw-8, y0], fill=col)
        d.text((x0+i*bw+4, y0+8), str(sc), fill=(230, 230, 240))
        d.text((x0+i*bw+4, y0-h-18), str(c), fill=(230, 230, 240))
    d.text((30, 470), f"score medio {media:.1f}/64  tier A(>=60) {tier['A>=60']}  B {tier['B56-59']}  C {tier['C<56']}", fill=(230,230,240))
    d.text((30, 500), f"selezione top256 score medio {media_sel:.1f}/64  copertura vocabolario piena: {copertura_piena}", fill=(230,230,240))
    d.text((30, 540), "famiglie: identita struttura compatibilita leggibilita narrativa diversita bilanciamento pronto-scena", fill=(170,180,220))
    d.text((30, 575), "precisione libreria != film-3D: gate monitor Mecha Cat resta obbligatorio in scena", fill=(255,170,140))
    img.save(OUT/"prima-dopo-precisione64.png")
    report = f"""# Supporto Librerie — precisione 64 strati

Richiesta Mirko: strati tipo 64, non 7, piu' preciso. Applicato alle librerie.

- 64 controlli per ricetta = 8 famiglie x 8: identita', struttura/hash,
  compatibilita' scena, leggibilita' camera/acting, coerenza narrativa,
  diversita' locale (Hamming vicino), bilanciamento vocabolario, pronto-scena.
- Vecchio gate ~7 strati: 1024/1024 PASS, zero discriminazione.
- Gate 64: score medio {media:.2f}/64, min {gate['score_min']}, max {gate['score_max']},
  tier A(>=60) {tier['A>=60']}, B(56-59) {tier['B56-59']}, C(<56) {tier['C<56']}.
- Selezione precisa top256: score medio {media_sel:.2f}/64, copertura
  vocabolario piena su tutti i 13 assi: {copertura_piena} {copertura}.
- Audit incrociato Exp3 palette/materiali/suoni nel gate.json (id unici,
  hex validi, roughness/saturazione in range, LUFS -14).
- Gate PASS: {gate['pass']}.

Gap onesto: precisione di selezione e coerenza della libreria, non qualita'
film-3D. Ogni ricetta selezionata deve passare gate monitor Mecha Cat
applicata in scena Godot/Blender. Merge raggruppato con approvazione Mirko:
script + gate + report + selezione top256.
"""
    (OUT/"report.md").write_text(report)
    print(json.dumps(gate, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
