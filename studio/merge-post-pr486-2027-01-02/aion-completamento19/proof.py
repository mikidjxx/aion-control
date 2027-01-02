"""Proof Completamento19: piano minimo verso >=64, prima/dopo, gate."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from completamento19 import (ASSI, LIVELLO_REALE, MINIMI, REGOLE_DURE,
                             TARGET, TARGET_SICURO, audit_cartelle, livello,
                             onde, ottimizza)

QUI = Path(__file__).parent
YOUR_FILES = QUI.parent


def prima_dopo(assi_dopo: dict, proiettato: float) -> None:
    W, H = 1080, 640
    img = Image.new("RGB", (W, H), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((40, 24), "AION Completamento19: da 58,6 a >=64 (proiezione)",
           fill=(255, 214, 90))
    d.text((40, 48), "grigio = ora   oro = dopo completamento   linea = target 64",
           fill=(200, 200, 220))
    etichette = {"forme": "Forme/sculpt", "acting": "Acting", "movimenti": "Movimenti",
                 "shader": "Shader/PBR", "ambienti": "Ambienti", "colori": "Colori",
                 "suoni_vfx": "Suoni/VFX"}
    y = 100
    for asse, prima in ASSI.items():
        dopo = assi_dopo[asse]
        d.text((40, y + 4), etichette[asse], fill=(240, 240, 250))
        x0, x1 = 240, 980
        d.rectangle([x0, y, x0 + (x1 - x0) * prima / 100, y + 16], fill=(110, 110, 140))
        d.rectangle([x0, y + 20, x0 + (x1 - x0) * dopo / 100, y + 36], fill=(255, 180, 40))
        tx = x0 + (x1 - x0) * TARGET / 100
        d.line([tx, y - 2, tx, y + 38], fill=(80, 230, 200), width=3)
        d.text((x1 + 8, y + 8), f"{prima}->{dopo}", fill=(240, 240, 250))
        y += 62
    d.text((40, y + 10),
           f"Livello reale {LIVELLO_REALE}  ->  proiettato {proiettato}  "
           f"(target {TARGET}, sicuro {TARGET_SICURO})",
           fill=(255, 214, 90))
    d.text((40, y + 36), "Sale davvero solo dopo ri-valutazione Monitor della proof fusa.",
           fill=(200, 200, 220))
    img.save(QUI / "prima-dopo.png")


def main() -> None:
    ris = ottimizza()
    assi_dopo, proiettato = ris["assi"], livello(ris["assi"])
    piano_onde = onde(ris["scelti"])
    audit = audit_cartelle(YOUR_FILES)
    # confronto: tutti gli interventi vs piano minimo
    from completamento19 import INTERVENTI, applica
    costo_tutti = sum(iv["costo"] for iv in INTERVENTI)
    livello_tutti = livello(applica(INTERVENTI))

    prima_dopo(assi_dopo, proiettato)
    piano = {
        "livello_reale": LIVELLO_REALE, "target_mirko": TARGET,
        "target_sicuro": TARGET_SICURO, "livello_proiettato": proiettato,
        "assi_prima": ASSI, "assi_dopo_proiettati": assi_dopo,
        "minimi_credibili": MINIMI,
        "interventi_scelti": [{"id": iv["id"], "costo_minuti": iv["costo"],
                                "ram_mb": iv["ram"], "pesante": iv["pesante"],
                                "cosa": iv["cosa"]} for iv in ris["scelti"]],
        "costo_piano_minuti": ris["costo"],
        "costo_tutti_interventi_minuti": costo_tutti,
        "livello_se_tutti": livello_tutti,
        "onde_anti_contesa": piano_onde,
        "audit_consegne": audit,
        "regole_dure": REGOLE_DURE,
    }
    (QUI / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))

    checks = {
        "base_calibrata_su_barra_reale": abs(livello(ASSI) - LIVELLO_REALE) <= 0.15,
        "proiettato_sopra_target_64": proiettato >= TARGET,
        "proiettato_sopra_margine_sicuro": proiettato >= TARGET_SICURO,
        "minimi_assi_deboli_rispettati": all(assi_dopo[a] >= m for a, m in MINIMI.items()),
        "piano_piu_economico_di_tutti": ris["costo"] < costo_tutti,
        "onde_max_1_pesante": all(
            sum(1 for iv in ris["scelti"] if iv["id"] in onda and iv["pesante"]) <= 1
            for onda in piano_onde),
        "onde_ram_entro_5200": all(
            sum(iv["ram"] for iv in ris["scelti"] if iv["id"] in onda) <= 5200
            for onda in piano_onde),
        "deterministico": ottimizza()["costo"] == ris["costo"],
    }
    gate = {
        "agente": "Completamento19-30", "pass": all(checks.values()),
        "checks": checks, "livello_reale": LIVELLO_REALE,
        "livello_proiettato": proiettato, "target": TARGET,
        "costo_piano_minuti": ris["costo"], "audit_consegne": audit,
        "monitor_film3d": "FAIL finche' forme/acting < 85: il 64 e' tappa, non film-3D",
        "zero_spend": True, "niente_carta": True, "merge": "nessuno, raggruppato con approvazione Mirko",
    }
    (QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

    scelti_md = "\n".join(
        f"- `{iv['id']}` ({iv['costo']} min): {iv['cosa']}" for iv in ris["scelti"])
    onde_md = "\n".join(f"{i+1}. {', '.join(o)}" for i, o in enumerate(piano_onde))
    report = f"""# Completamento19-30 — percorso minimo credibile verso qualità >=64

## Stato reale
- Livello animazione barra aggiornata: **{LIVELLO_REALE}/100** (target Mirko >= {TARGET:.0f},
  margine sicuro usato nel piano {TARGET_SICURO}).
- Assi prima: {ASSI}. Colli di bottiglia: forme {ASSI['forme']}, acting {ASSI['acting']},
  ambienti {ASSI['ambienti']}.
- Audit consegne `aion-*`: {audit['cartelle']} cartelle, {audit['complete_4su4']} complete
  4/4 (gate+report+script+prima/dopo), {audit['incomplete']} incomplete da chiudere
  prima di aprire lavoro nuovo.

## Piano ottimizzato (ricerca esatta su sottoinsiemi)
Costo piano **{ris['costo']} minuti-macchina** contro {costo_tutti} facendo tutti gli
interventi; livello proiettato **{proiettato}** (tutti: {livello_tutti}).
Vincoli credibilità: forme>={MINIMI['forme']}, acting>={MINIMI['acting']},
ambienti>={MINIMI['ambienti']} — il 64 non si raggiunge con sola cosmetica/post.

Interventi scelti (moduli già consegnati da fondere/applicare, non da zero):
{scelti_md}

Assi dopo (proiezione): {assi_dopo}.

Onde anti-contesa (max 1 pesante, RAM <= 5200 MB):
{onde_md}

## Gate
{json.dumps(checks, indent=2, ensure_ascii=False)}

## Gap onesto
Proiezione da modello calibrato sulla barra 58,6, non qualità misurata: il livello
sale davvero solo quando gli interventi sono applicati alla proof fusa e il Monitor
(pixel + semantico) ri-valuta forme/acting. Monitor film-3D resta **FAIL** finché
forme/acting < 85; 64 è la tappa intermedia verso 70 cartoon 3D credibile e 100 film-3D.
Zero spend, niente carta, nessun sotto-agente, nessun merge: moduli leggeri nel merge
raggruppato con approvazione Mirko, PNG/piano fuori repo.
"""
    (QUI / "report.md").write_text(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
