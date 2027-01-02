#!/usr/bin/env python3
"""AION ToolMuseLevel3 - runtime strumenti livello Muse dentro AION.

Originale, sola stdlib, zero spend, niente carta.
Replica i MECCANISMI generici di un agente moderno (non codice proprietario):
1. Registro tool con schema JSON + validazione argomenti fail-closed
2. Memoria locale BM25 (cerca nei report AION veri, come memory_search)
3. Pianificatore DAG: dipendenze -> onde anti-contesa (max 1 pesante)
4. Gate permessi: azioni vietate bloccate, approvazioni raggruppate
5. Esecuzione con timeout + checkpoint/resume + log a catena hash
"""
import hashlib, json, math, os, re, time
from collections import Counter, defaultdict

VIETATE = ("carta", "pagamento", "spesa", "youtube diretto", "everx",
           "minimax", "hunyuan", "kaggle pubblicabile", "password in chat")
TIPI = {"string": str, "number": (int, float), "integer": int,
        "boolean": bool, "array": list, "object": dict}

# ---------- 1. Registro tool + validazione schema ----------
class RegistroTool:
    def __init__(self): self.tool = {}
    def registra(self, nome, descrizione, schema, fn, pesante=False):
        assert nome not in self.tool, f"tool duplicato {nome}"
        self.tool[nome] = dict(nome=nome, descrizione=descrizione,
                               schema=schema, fn=fn, pesante=pesante)
    def valida(self, nome, args):
        if nome not in self.tool: return [f"tool sconosciuto: {nome}"]
        s = self.tool[nome]["schema"]; errori = []
        for campo in s.get("required", []):
            if campo not in args: errori.append(f"manca campo obbligatorio: {campo}")
        for campo, val in args.items():
            spec = s.get("properties", {}).get(campo)
            if spec is None:
                errori.append(f"campo non dichiarato: {campo}"); continue
            t = spec.get("type")
            if t and not isinstance(val, TIPI[t]) or (t != "boolean" and isinstance(val, bool) and t in ("number", "integer")):
                errori.append(f"{campo}: atteso {t}"); continue
            if "enum" in spec and val not in spec["enum"]:
                errori.append(f"{campo}: valore fuori enum {spec['enum']}")
            if t in ("number", "integer"):
                if "minimum" in spec and val < spec["minimum"]: errori.append(f"{campo} < {spec['minimum']}")
                if "maximum" in spec and val > spec["maximum"]: errori.append(f"{campo} > {spec['maximum']}")
        return errori
    def chiama(self, nome, args, timeout_s=30):
        errori = self.valida(nome, args)
        if errori: return dict(ok=False, errori=errori)   # fail-closed: mai eseguire args invalidi
        t0 = time.time(); out = self.tool[nome]["fn"](**args)
        dt = time.time() - t0
        return dict(ok=dt <= timeout_s, risultato=out, secondi=round(dt, 4),
                    timeout=dt > timeout_s)

# ---------- 2. Memoria locale BM25 ----------
class MemoriaBM25:
    def __init__(self): self.doc = []; self.df = Counter(); self.lung = []
    def indicizza(self, cartella, max_doc=400, max_byte=60000):
        nomi = sorted(n for n in os.listdir(cartella) if n.endswith(".md"))[:max_doc]
        for n in nomi:
            try:
                testo = open(os.path.join(cartella, n), encoding="utf-8", errors="ignore").read(max_byte)
            except OSError: continue
            tok = re.findall(r"[a-zà-ù0-9]{3,}", testo.lower())
            if not tok: continue
            self.doc.append((n, Counter(tok))); self.lung.append(len(tok))
            for t in set(tok): self.df[t] += 1
        self.avg = sum(self.lung) / max(1, len(self.lung)); return len(self.doc)
    def cerca(self, query, k=5, k1=1.5, b=0.75):
        termini = re.findall(r"[a-zà-ù0-9]{3,}", query.lower()); N = len(self.doc)
        punteggi = []
        for i, (nome, tf) in enumerate(self.doc):
            s = 0.0
            for t in termini:
                if t not in tf: continue
                idf = math.log(1 + (N - self.df[t] + 0.5) / (self.df[t] + 0.5))
                s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * self.lung[i] / self.avg))
            if s > 0: punteggi.append((round(s, 3), nome))
        return sorted(punteggi, reverse=True)[:k]

# ---------- 3+4. Pianificatore DAG + gate permessi ----------
def pianifica(task, max_leggeri=3):
    """task: dict id,titolo,pesante,dipende[]. Ritorna onde, bloccate, gruppi merge."""
    bloccate, ok = [], {}
    for t in task:
        basso = t["titolo"].lower()
        colpita = [v for v in VIETATE if v in basso]
        if colpita: bloccate.append(dict(id=t["id"], motivo=colpita))
        else: ok[t["id"]] = t
    onde, fatti, restanti = [], set(), dict(ok)
    while restanti:
        pronti = [t for t in restanti.values()
                  if all(d in fatti or d not in ok for d in t.get("dipende", []))]
        if not pronti: raise ValueError("ciclo nelle dipendenze")
        pesanti = [t for t in pronti if t.get("pesante")]
        onda = pesanti[:1] + [t for t in pronti if not t.get("pesante")][:max_leggeri]
        onde.append([t["id"] for t in onda])
        for t in onda: fatti.add(t["id"]); del restanti[t["id"]]
    gruppi = [list(fatti)[i:i+5] for i in range(0, len(fatti), 5)]  # ~5 task = 1 approvazione
    return dict(onde=onde, bloccate=bloccate, gruppi_merge=len(gruppi),
                pianificate=len(fatti))

# ---------- 5. Checkpoint + log catena hash ----------
class Checkpoint:
    def __init__(self, percorso): self.percorso = percorso; self.stato = {"fatte": [], "hash": "0"*16}
    def segna(self, task_id, esito):
        rec = f"{self.stato['hash']}|{task_id}|{esito}"
        self.stato["hash"] = hashlib.sha256(rec.encode()).hexdigest()[:16]
        self.stato["fatte"].append(task_id)
        tmp = self.percorso + ".tmp"
        json.dump(self.stato, open(tmp, "w")); os.replace(tmp, self.percorso)  # atomico
    def riprendi(self):
        if os.path.exists(self.percorso):
            self.stato = json.load(open(self.percorso))
        return self.stato
