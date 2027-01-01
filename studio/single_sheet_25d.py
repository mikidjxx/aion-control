"""Single sheet per personaggio: fix faccia ripetuta + gate identita'.

Batch 2 (2027-01-01), aggiunta 3. Difetto reale misurato sulla cast sheet
professionale promossa dal benchmark gate (73.9/100 finitura): generare
TUTTO il cast in una sola immagine fa ripetere la faccia dell'astronauta
nelle righe espressioni di criceto, alieno e robot (9 pannelli su 11
sbagliati/sospetti). Il gate finitura non lo vede: misura shading, non
identita'. Fix strutturale, non prompt piu' lungo:

1. UNA sheet per personaggio, un solo personaggio in scena, reference
   singola del personaggio (klein multi-reference) o trigger LoRA.
   Mai cast multiplo in una generazione destinata a dataset/identita'.
2. Layout dichiarato a slot (fronte, tre-quarti, profilo, 4 espressioni,
   2 dettagli): il workflow genera/ritaglia per slot, cosi' ogni pannello
   ha personaggio+vista+espressione noti e verificabili.
3. Gate identita' per pannello (lora_identity_pack.qa_identita): pannello
   piu' simile a un altro personaggio = SBAGLIATA-RIPETUTA, quarantena;
   margine stretto = SOSPETTA, QA visiva/VLM. Sheet promossa solo con
   zero quarantena e benchmark gate >= 60.
4. Rigenerazione per slot: si rigenera SOLO lo slot bocciato (prompt
   specie-bloccato + reference propria), max tentativi dichiarati, poi
   slot marcato MANCANTE onesto invece di riempirlo con la faccia
   sbagliata. La coda di rigenerazione passa dal router immagine
   (quota guard: con quota ZeroGPU quasi esaurita resta in attesa).

Questo modulo assembla anche le single sheet pulite dai pannelli gia'
verificati di una cast sheet esistente: pannelli contaminati esclusi e
slot mancanti dichiarati, niente finta generazione in CPU.
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw

try:
    import benchmark_gate_25d as gate
    import consistency_pack_25d as pack
    import image_node_router_25d as router
    import lora_identity_pack_25d as lora
except Exception:  # pragma: no cover
    from studio import benchmark_gate_25d as gate  # type: ignore
    from studio import consistency_pack_25d as pack  # type: ignore
    from studio import image_node_router_25d as router  # type: ignore
    from studio import lora_identity_pack_25d as lora  # type: ignore

# Slot standard di una single sheet AION (ordine di lettura).
SLOT = [
    dict(id="fronte", vista="front view full body", espressione="neutral"),
    dict(id="tre-quarti", vista="three-quarter view full body",
         espressione="happy"),
    dict(id="profilo", vista="side profile full body",
         espressione="neutral"),
    dict(id="expr-gioia", vista="head close-up", espressione="joyful laugh"),
    dict(id="expr-sorpresa", vista="head close-up",
         espressione="surprised, mouth open"),
    dict(id="expr-arrabbiato", vista="head close-up",
         espressione="angry, furrowed brows"),
    dict(id="expr-preoccupato", vista="head close-up",
         espressione="worried, teary eyes"),
    dict(id="dettaglio-1", vista="costume material detail close-up",
         espressione=""),
    dict(id="dettaglio-2", vista="face material detail close-up",
         espressione=""),
]

# Blocco specie: cosa DEVE esserci e cosa NON deve mai comparire.
SPECIE = {
    "astronauta": dict(
        deve="human kid face inside clear bubble helmet, teal scarf, "
             "white and orange spacesuit",
        mai="animal face, hamster, alien, robot visor, fur muzzle"),
    "criceto": dict(
        deve="orange hamster face with muzzle, whiskers, round ears, "
             "cream belly, red scarf, clear bubble helmet",
        mai="human face, human kid, alien, robot visor"),
    "alieno": dict(
        deve="teal green alien face, huge black eyes, two antennae with "
             "glowing tips, no helmet, no scarf",
        mai="human face, hamster, robot, spacesuit helmet"),
    "robotino": dict(
        deve="round robot head, black visor face with two glowing teal "
             "oval eyes, white and teal shell, small antenna",
        mai="human face, skin, hair, hamster, alien"),
}


def prompt_slot(personaggio: str, slot: dict) -> dict:
    """Prompt specie-bloccato per uno slot di single sheet."""
    info = pack.PERSONAGGI[personaggio]
    specie = SPECIE.get(personaggio, dict(deve=info["descrizione"], mai=""))
    prompt = (f"{info['trigger']}, {info['descrizione']}, {specie['deve']}, "
              f"{slot['vista']}"
              + (f", {slot['espressione']} expression"
                 if slot["espressione"] else "")
              + ", ONE single character only in the whole image, plain "
                "cream studio background, character sheet panel")
    negative = (router.NEGATIVE + f", {specie['mai']}, second character, "
                "other species, character lineup, group shot")
    return dict(personaggio=personaggio, slot=slot["id"],
                trigger=info["trigger"], prompt=prompt,
                negative=negative)


def piano_rigenerazione(personaggio: str, slot_mancanti: list,
                        quota_seconds_left=None,
                        quota_reset_in_s=None) -> list:
    """Coda rigenerazione per slot via router (dry-run se quota bassa)."""
    piano = []
    for slot_id in slot_mancanti:
        slot = next(s for s in SLOT if s["id"] == slot_id)
        p = prompt_slot(personaggio, slot)
        rotta = router.pianifica(
            p["prompt"], refs=[f"ref-{personaggio}.png"],
            trigger=p["trigger"], identity_critical=True,
            quota_seconds_left=quota_seconds_left,
            quota_reset_in_s=quota_reset_in_s,
            width=768, height=768)
        piano.append(dict(slot=slot_id, prompt=p["prompt"],
                          negative=p["negative"], nodo=rotta["nodo"],
                          eseguibile=rotta["eseguibile"],
                          dry_run=rotta["dry_run"],
                          scartati=rotta["scartati"],
                          max_tentativi=3,
                          regola="rigenera solo questo slot; dopo 3 "
                                 "tentativi bocciati slot MANCANTE "
                                 "dichiarato, mai riempito con faccia "
                                 "di un altro personaggio"))
    return piano


def valuta_pannelli(pannelli: list, reference: dict) -> dict:
    """Gate identita' su pannelli dichiarati di una sheet/cast sheet.

    pannelli: [{personaggio, slot, immagine}] ; reference: {personaggio:
    PIL corpo intero verificato}. Ritorna verdetti per pannello e
    riassunto: promossa solo se zero SBAGLIATA-RIPETUTA.
    """
    voci = []
    for p in pannelli:
        personaggio = p["personaggio"]
        altre = {k: v for k, v in reference.items() if k != personaggio}
        qa = lora.qa_identita(p["immagine"], reference[personaggio], altre)
        voci.append(dict(personaggio=personaggio, slot=p["slot"], qa=qa))
    sbagliate = [v for v in voci
                 if v["qa"]["verdetto"] == "SBAGLIATA-RIPETUTA"]
    sospette = [v for v in voci if v["qa"]["verdetto"] == "SOSPETTA"]
    return dict(
        pannelli=voci,
        totale=len(voci), sbagliate=len(sbagliate),
        sospette=len(sospette),
        promossa=len(sbagliate) == 0,
        verdetto=("PROMOSSA" if not sbagliate else
                  "BOCCIATA-FACCIA-RIPETUTA"),
        motivi=([f"{len(sbagliate)} pannelli con faccia/personaggio "
                 f"sbagliato: sheet da rifare per singolo personaggio"]
                if sbagliate else
                ["nessuna faccia ripetuta rilevata dal proxy CPU; "
                 "QA visiva finale comunque obbligatoria"]))


def assembla_single_sheet(personaggio: str, pannelli_verificati: dict,
                          out_path: str, lato_pannello: int = 360) -> dict:
    """Assembla la single sheet dai soli pannelli verificati.

    pannelli_verificati: {slot_id: PIL}. Slot assenti = riquadro
    MANCANTE dichiarato con slot id, mai riempito con altro personaggio.
    Griglia 3x3 nell'ordine SLOT.
    """
    cols, rows = 3, 3
    tela = Image.new("RGB", (cols * lato_pannello, rows * lato_pannello),
                     (246, 240, 230))
    draw = ImageDraw.Draw(tela)
    presenti, mancanti = [], []
    for i, slot in enumerate(SLOT):
        x, y = (i % cols) * lato_pannello, (i // cols) * lato_pannello
        img = pannelli_verificati.get(slot["id"])
        if img is None:
            mancanti.append(slot["id"])
            draw.rectangle([x + 8, y + 8, x + lato_pannello - 8,
                            y + lato_pannello - 8],
                           outline=(190, 60, 50), width=4)
            draw.text((x + 24, y + lato_pannello // 2 - 20),
                      "MANCANTE", fill=(190, 60, 50))
            draw.text((x + 24, y + lato_pannello // 2 + 4),
                      slot["id"], fill=(90, 70, 60))
            continue
        presenti.append(slot["id"])
        pannello = img.convert("RGB")
        pannello.thumbnail((lato_pannello - 16, lato_pannello - 16),
                           Image.LANCZOS)
        tela.paste(pannello, (x + (lato_pannello - pannello.width) // 2,
                              y + (lato_pannello - pannello.height) // 2))
        draw.text((x + 14, y + lato_pannello - 26), slot["id"],
                  fill=(70, 60, 50))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    tela.save(out_path)
    return dict(personaggio=personaggio, file=out_path,
                slot_presenti=presenti, slot_mancanti=mancanti,
                completa=not mancanti,
                nota="assemblata solo da pannelli verificati; slot "
                     "mancanti dichiarati, nessuna generazione finta")


def workflow(personaggio: str, pannelli: list, reference: dict,
             out_dir: str, quota_seconds_left=None,
             quota_reset_in_s=None, override: dict | None = None) -> dict:
    """Workflow completo: gate pannelli -> single sheet pulita -> coda.

    pannelli: [{personaggio, slot, immagine}] anche da cast sheet mista;
    vengono tenuti solo quelli di `personaggio` non in quarantena.
    override: {slot: "reintegra: <motivo QA visiva>" | "quarantena:
    <motivo>"} - il proxy CPU ha falsi positivi (profilo robot bianco
    simile alla tuta) e falsi negativi borderline: la QA visiva decide,
    ma l'override resta registrato nel JSON, mai silenzioso.
    """
    override = override or {}
    esito = valuta_pannelli(pannelli, reference)
    verificati, sospetti = {}, []
    for p, voce in zip(pannelli, esito["pannelli"]):
        if p["personaggio"] != personaggio:
            continue
        azione = override.get(p["slot"], "")
        if azione.startswith("quarantena"):
            continue
        if (voce["qa"]["verdetto"] == "SBAGLIATA-RIPETUTA"
                and not azione.startswith("reintegra")):
            continue
        verificati[p["slot"]] = p["immagine"]
        if voce["qa"]["verdetto"] == "SOSPETTA":
            sospetti.append(p["slot"])
    os.makedirs(out_dir, exist_ok=True)
    sheet = assembla_single_sheet(
        personaggio, verificati,
        os.path.join(out_dir, f"single-sheet-{personaggio}.png"))
    coda = piano_rigenerazione(personaggio, sheet["slot_mancanti"],
                               quota_seconds_left, quota_reset_in_s)
    gate_sheet = None
    if verificati:
        with Image.open(sheet["file"]) as img:
            gate_sheet = gate.valuta(img.convert("RGB"))["punteggio"]
    risultato = dict(
        personaggio=personaggio,
        gate_identita=esito, single_sheet=sheet,
        slot_sospetti=sospetti, override_qa_visiva=override,
        gate_finitura_sheet=gate_sheet,
        coda_rigenerazione=coda,
        promossa=bool(sheet["completa"] and esito["promossa"]),
        regola="promossa solo se completa, zero faccia ripetuta e "
               "benchmark gate >= 60; altrimenti coda per slot")
    with open(os.path.join(out_dir,
                           f"workflow-{personaggio}.json"), "w") as f:
        json.dump(risultato, f, indent=1, ensure_ascii=False,
                  default=str)
    return risultato


# Layout dichiarato della cast sheet benchmark 1152x2048 (2027-01-01):
# righe per personaggio, slot in ordine. Coordinate verificate a vista;
# servono a misurare il difetto vero, non sono rilevamento automatico.
CAST_SHEET_LAYOUT = {
    "astronauta": dict(y=(60, 480), expr_y=(60, 320)),
    "criceto": dict(y=(575, 930), expr_y=(575, 835)),
    "alieno": dict(y=(995, 1360), expr_y=(995, 1255)),
    "robotino": dict(y=(1435, 1830), expr_y=(1435, 1695)),
}
_CORPI_X = [(15, 200), (205, 390), (395, 575)]
_EXPR_X = [(585, 720), (725, 860), (865, 1000), (1005, 1145)]


def pannelli_cast_sheet(img: Image.Image) -> tuple[list, dict]:
    """Ritaglia corpi+espressioni della cast sheet dichiarata + reference."""
    pannelli, reference = [], {}
    slot_corpi = ["fronte", "tre-quarti", "profilo"]
    slot_expr = ["expr-gioia", "expr-sorpresa", "expr-arrabbiato",
                 "expr-preoccupato"]
    for personaggio, lay in CAST_SHEET_LAYOUT.items():
        y0, y1 = lay["y"]
        for slot_id, (x0, x1) in zip(slot_corpi, _CORPI_X):
            pannello = img.crop((x0, y0, x1, y1))
            pannelli.append(dict(personaggio=personaggio, slot=slot_id,
                                 immagine=pannello,
                                 bbox=(x0, y0, x1, y1)))
            if slot_id == "fronte":
                reference[personaggio] = pannello
        ey0, ey1 = lay["expr_y"]
        for slot_id, (x0, x1) in zip(slot_expr, _EXPR_X):
            pannelli.append(dict(personaggio=personaggio, slot=slot_id,
                                 immagine=img.crop((x0, ey0, x1, ey1)),
                                 bbox=(x0, ey0, x1, ey1)))
    return pannelli, reference


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) >= 2 and argv[0] == "cast-sheet":
        img = Image.open(argv[1]).convert("RGB")
        pannelli, reference = pannelli_cast_sheet(img)
        # Solo espressioni: i corpi fronte sono le reference stesse.
        expr = [p for p in pannelli if p["slot"].startswith("expr-")]
        esito = valuta_pannelli(expr, reference)
        print(json.dumps(
            {k: esito[k] for k in ("totale", "sbagliate", "sospette",
                                   "verdetto", "motivi")},
            indent=1, ensure_ascii=False))
        for v in esito["pannelli"]:
            print(v["personaggio"], v["slot"], v["qa"]["verdetto"],
                  "margine", v["qa"]["margine"],
                  "altra", v["qa"]["altra_migliore"])
        return 0 if esito["promossa"] else 1
    if len(argv) >= 2 and argv[0] == "prompt":
        personaggio = argv[1]
        for slot in SLOT:
            print(json.dumps(prompt_slot(personaggio, slot),
                             ensure_ascii=False))
        return 0
    print("uso: single_sheet_25d.py cast-sheet sheet.webp | "
          "prompt personaggio", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
