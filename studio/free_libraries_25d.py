"""Librerie gratuite modelli/asset + motori gioco per AION.

Retrieve-first: prima cerca nel catalogo locale e nelle fonti CC0 con API,
poi genera. Regole dure: zero spese, niente account creati da AION,
niente scraping vietato, licenza verificata per asset quando la fonte
non e' CC0 uniforme, niente redistribuzione di file grezzi quando la
licenza lo vieta (Mixamo, Quaternius QAL), niente modelli con licenza
che esclude l'UE/Italia (Hunyuan, MiniMax H3).

Il modulo decide e valida; i download veri passano solo dalle API
ufficiali (Poly Haven, ambientCG) con User-Agent AION e cache locale.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
import zipfile

UA = ("AION-STUDIO/1.0 (https://github.com/mikidjxx/aion-control; "
      "cartoon engine asset library)")

# Fonte -> regole verificate 2027-01-01 (docs/librerie-gratuite-giochi.md)
FONTI = {
    "poly-haven": dict(
        nome="Poly Haven", tipi=["modelli", "texture", "hdri"],
        licenza="CC0", commerciale=True, credito=False,
        api="https://api.polyhaven.com", account=False,
        automazione="api-ufficiale",
        nota="API senza chiave; User-Agent obbligatorio; credito "
             "visibile se si mostra l'API live, asset scaricati liberi"),
    "ambientcg": dict(
        nome="ambientCG", tipi=["materiali-pbr", "hdri", "modelli"],
        licenza="CC0", commerciale=True, credito=False,
        api="https://ambientcg.com/api/v3/assets", account=False,
        automazione="api-ufficiale",
        nota="materiali PBR/HDRI CC0, API v3 senza chiave, cache locale"),
    "kenney": dict(
        nome="Kenney", tipi=["modelli", "sprite", "ui", "audio"],
        licenza="CC0", commerciale=True, credito=False,
        api=None, account=False, automazione="download-manuale-pack",
        nota="kit coerenti GLB/FBX/OBJ; niente API: pack scelti a mano, "
             "poi catalogati retrieve-first"),
    "quaternius": dict(
        nome="Quaternius", tipi=["modelli", "personaggi", "animazioni"],
        licenza="CC0-o-QAL-per-pack", commerciale=True, credito=False,
        api=None, account=False, automazione="download-manuale-pack",
        nota="QAL: uso commerciale ok, vietata redistribuzione dei "
             "file grezzi; controllare licenza del pack"),
    "sketchfab-cc": dict(
        nome="Sketchfab CC", tipi=["modelli"],
        licenza="per-modello", commerciale="solo-CC0-CCBY",
        credito="CCBY-si", api="https://api.sketchfab.com/v3",
        account=True, automazione="manuale-account-mirko",
        nota="download richiede account Sketchfab di Mirko; solo "
             "CC0/CC-BY, mai NC/ND/Standard/Editorial/NoAI; "
             "attribuzione segue l'asset"),
    "mixamo": dict(
        nome="Mixamo", tipi=["animazioni", "rig", "personaggi"],
        licenza="Adobe-royalty-free", commerciale=True, credito=False,
        api=None, account=True, automazione="manuale-account-mirko",
        nota="gratis con Adobe ID personale; uso in film/giochi ok; "
             "vietata redistribuzione file grezzi e training AI; "
             "solo umanoidi bipedi"),
    "opengameart": dict(
        nome="OpenGameArt", tipi=["sprite", "texture", "audio", "modelli"],
        licenza="per-asset", commerciale="dipende", credito="dipende",
        api=None, account=False, automazione="manuale-verifica-licenza",
        nota="CC0/CC-BY/CC-BY-SA/OGA-BY/GPL per asset: AION accetta "
             "solo CC0 e CC-BY con credito registrato"),
    "itch-free": dict(
        nome="itch.io free assets", tipi=["sprite", "modelli", "audio"],
        licenza="per-pack", commerciale="dipende", credito="dipende",
        api=None, account=False, automazione="manuale-verifica-licenza",
        nota="prezzo 0 non e' licenza: leggere campo Asset license; "
             "solo CC0/CC-BY espliciti"),
    "huggingface-modelli": dict(
        nome="Hugging Face modelli", tipi=["modelli-ai"],
        licenza="per-modello", commerciale="solo-Apache-MIT",
        credito=False, api="https://huggingface.co/api/models",
        account=False, automazione="api-ufficiale",
        nota="Wan/FLUX schnell/klein4B/Z-Image Apache; vietati in UE "
             "Hunyuan/MiniMax; FLUX dev/klein9B non commerciali"),
}

MOTORI_GIOCO = {
    "godot": dict(licenza="MIT", royalty=0, ruolo="principale AION",
                  nota="gia' nel motore: scene 3D, Movie Maker, glTF"),
    "three-babylon": dict(licenza="MIT/Apache-2.0", royalty=0,
                          ruolo="webgl-headless",
                          nota="gia' nel motore: toon/outline/bloom, glTF"),
    "blender": dict(licenza="GPL-3.0", royalty=0, ruolo="dcc-rig-render",
                    nota="output liberi; Rigify/glTF inclusi; addon "
                         "gratuiti GPL, Auto-Rig Pro a pagamento escluso"),
    "defold": dict(licenza="Defold License", royalty=0,
                   ruolo="2d-leggero", nota="gratis, no vendita motore"),
    "bevy": dict(licenza="MIT/Apache-2.0", royalty=0, ruolo="ecs-rust",
                 nota="code-first, niente editor visuale"),
    "o3de": dict(licenza="Apache-2.0/MIT", royalty=0, ruolo="3d-pesante",
                 nota="alta fedelta', setup pesante, dopo Godot"),
    "unity": dict(licenza="proprietaria", royalty=0,
                  ruolo="solo-se-serve",
                  nota="Personal gratis sotto $200k ricavi/fondi; "
                       "account richiesto, non percorso principale"),
    "unreal": dict(licenza="proprietaria", royalty="5% sopra $1M",
                   ruolo="benchmark-qualita",
                   nota="gratis fino a $1M per prodotto; pesante, "
                        "account Epic, non percorso principale"),
}

LICENZE_ACCETTATE = {"CC0", "CC-BY", "Apache-2.0", "MIT",
                     "Adobe-royalty-free", "QAL"}
LICENZE_VIETATE = {"CC-BY-NC", "CC-BY-ND", "CC-BY-NC-SA", "GPL-asset",
                   "Standard", "Editorial", "Hunyuan", "MiniMax",
                   "FLUX-non-commercial", "sconosciuta"}


def valida_licenza(licenza: str, fonte: str = "") -> dict:
    """Gate licenze: promuove solo cio' che AION puo' usare in UE
    commercialmente, con obblighi espliciti."""
    lic = (licenza or "sconosciuta").strip()
    if lic in LICENZE_VIETATE or "NC" in lic or "ND" in lic:
        return dict(ok=False, licenza=lic,
                    motivo="licenza vietata/non commerciale/UE esclusa")
    if lic not in LICENZE_ACCETTATE:
        return dict(ok=False, licenza=lic,
                    motivo="licenza non in allowlist: verifica manuale")
    obblighi = []
    if lic == "CC-BY":
        obblighi.append("credito autore + link licenza + modifiche")
    if lic in ("Adobe-royalty-free", "QAL"):
        obblighi.append("mai redistribuire file grezzi")
    if lic in ("Apache-2.0", "MIT"):
        obblighi.append("conservare licenza/notices con i pesi")
    return dict(ok=True, licenza=lic, obblighi=obblighi,
                fonte=fonte, commerciale=True, ue=True)


def cerca(query: str, tipo: str = "") -> list[dict]:
    """Retrieve-first: fonti ordinate per automazione legale.

    Prima API CC0 senza account, poi pack manuali CC0, poi fonti
    per-asset con verifica. Mai scraping."""
    ordine = ["poly-haven", "ambientcg", "kenney", "quaternius",
              "huggingface-modelli", "sketchfab-cc", "mixamo",
              "opengameart", "itch-free"]
    risultati = []
    for chiave in ordine:
        f = FONTI[chiave]
        if tipo and tipo not in f["tipi"]:
            continue
        risultati.append(dict(fonte=chiave, query=query, **f))
    return risultati


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def polyhaven_cerca(query: str, tipo: str = "models") -> list[str]:
    """Ricerca vera via API ufficiale Poly Haven (CC0, niente scraping)."""
    q = urllib.parse.urlencode({"q": query, "t": tipo})
    dati = _get_json(f"https://api.polyhaven.com/search?{q}")
    return [r["slug"] for r in dati.get("results", [])]


def polyhaven_file(slug: str) -> dict:
    return _get_json(f"https://api.polyhaven.com/files/{slug}")


def ambientcg_cerca(query: str, limite: int = 5) -> list[dict]:
    q = urllib.parse.urlencode(
        {"q": query, "type": "material", "limit": limite,
         "include": "downloads"})
    dati = _get_json(f"https://ambientcg.com/api/v3/assets?{q}")
    return [dict(id=a["id"], downloads=a.get("downloads", []))
            for a in dati.get("assets", [])]


def scarica(url: str, destinazione: str, md5_atteso: str = "") -> dict:
    """Download singolo con hash e cache: mai ri-scaricare se presente."""
    if os.path.exists(destinazione) and os.path.getsize(destinazione) > 0:
        return dict(percorso=destinazione, cache=True,
                    byte=os.path.getsize(destinazione))
    os.makedirs(os.path.dirname(destinazione) or ".", exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    h = hashlib.md5()
    with urllib.request.urlopen(req, timeout=120) as r, \
            open(destinazione, "wb") as f:
        while True:
            blocco = r.read(1 << 20)
            if not blocco:
                break
            h.update(blocco)
            f.write(blocco)
    if md5_atteso and h.hexdigest() != md5_atteso:
        os.remove(destinazione)
        raise ValueError("md5 non corrisponde: file scartato")
    return dict(percorso=destinazione, cache=False,
                byte=os.path.getsize(destinazione), md5=h.hexdigest())


def qa_asset(percorso: str) -> dict:
    """QA import: formato, dimensione, zip sicuro, texture presenti."""
    ext = os.path.splitext(percorso)[1].lower()
    formati = {".glb", ".gltf", ".fbx", ".obj", ".zip", ".jpg",
               ".png", ".exr", ".hdr", ".blend"}
    esito = dict(percorso=percorso, formato=ext,
                 byte=os.path.getsize(percorso)
                 if os.path.exists(percorso) else 0,
                 ok=ext in formati and os.path.exists(percorso),
                 problemi=[])
    if ext == ".zip" and esito["ok"]:
        with zipfile.ZipFile(percorso) as z:
            nomi = z.namelist()
            esito["file_zip"] = nomi
            if any(n.startswith("/") or ".." in n.split("/")
                   for n in nomi):
                esito["ok"] = False
                esito["problemi"].append("zip con path pericolosi")
            esito["mappe_pbr"] = sorted(
                n for n in nomi if any(k in n.lower() for k in
                                       ("color", "normal", "roughness",
                                        "metalness", "ambientocclusion")))
    if not esito["ok"]:
        esito["problemi"].append("formato non supportato o file assente")
    return esito


def piano_import(formato: str, destinazione: str = "godot") -> dict:
    """Importer/retarget: strada per formato verso Godot/Blender/web."""
    fmt = formato.lower().lstrip(".")
    strade = {
        "glb": "import diretto Godot/three/Babylon/Blender",
        "gltf": "import diretto con texture esterne nella stessa cartella",
        "fbx": "Blender import -> retarget Mixamo/Rigify -> export GLB",
        "obj": "Blender import + materiali PBR -> export GLB",
        "zip": "estrai in cache, QA mappe, poi import per formato",
        "exr": "HDRI ambiente Godot/Blender, esposizione calibrata",
        "hdr": "HDRI ambiente Godot/Blender, esposizione calibrata",
    }
    return dict(formato=fmt, destinazione=destinazione,
                strada=strade.get(fmt, "formato da convertire in Blender"),
                retarget="ossa Mixamo->Rigify/Godot Skeleton3D, "
                         "scala metri, Y-up, root motion dichiarato")


def registra_asset(catalogo: list, asset: dict) -> list:
    """Retrieve-first: aggiunge solo con licenza promossa, niente doppioni."""
    gate = valida_licenza(asset.get("licenza", ""), asset.get("fonte", ""))
    if not gate["ok"]:
        raise ValueError(gate["motivo"])
    if any(a.get("id") == asset.get("id") for a in catalogo):
        return catalogo
    return catalogo + [dict(asset, obblighi=gate["obblighi"],
                            commerciale=True, ue=True)]


def stato() -> dict:
    return dict(fonti=FONTI, motori=MOTORI_GIOCO,
                regola="retrieve-first CC0/API prima di generare; "
                       "per-asset solo CC0/CC-BY verificati; account "
                       "solo Mirko manuale; zero spese/scraping")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "cerca" and len(argv) > 1:
        print(json.dumps(cerca(" ".join(argv[1:])), indent=1,
                         ensure_ascii=False))
    else:
        print(json.dumps(stato(), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
