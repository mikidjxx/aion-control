"""AION Engine Kernel — Shot Compiler originale.

Problema che risolve: il motore ha tanti moduli forti ma sparsi; ogni proof
ricalcola tutto da zero, scopre i FAIL solo a render finito e se si interrompe
perde il lavoro. Il kernel compila uno shot in un DAG unico:

1. CACHE PER HASH DI CONTENUTO: ogni nodo e' identificato da
   sha256(nome + parametri + hash degli input). Se niente cambia, il nodo
   non si ricalcola (0 esecuzioni). Se cambia un parametro, si ricalcola
   SOLO il sotto-grafo a valle (dirty propagation automatica via hash).
2. GATE PROXY FAIL-FAST: prima del render pieno, la pipeline gira a 1/4 di
   risoluzione e passa il gate monitor (saturazione/dettaglio/contrasto).
   Se boccia, si ferma li': niente render costoso sprecato, asse debole
   nominato subito.
3. BUDGET: ogni nodo dichiara un costo stimato; il kernel somma il costo
   dei soli nodi sporchi e rifiuta/rimanda se supera il budget CPU/RAM.
4. CHECKPOINT/RESUME: manifest atomico con hash e statistiche; la cache
   statica si salva su disco e al riavvio i nodi statici costano 0.

Zero dipendenze oltre numpy. Nessun LLM, nessuna GPU, nessuna carta.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np


def _hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, default=str).encode()
    return hashlib.sha256(raw).hexdigest()[:16]


@dataclass
class Node:
    name: str
    fn: Callable[..., Any]
    inputs: tuple[str, ...] = ()
    params: dict = field(default_factory=dict)
    static: bool = False          # True = non dipende dal frame (cachabile su disco)
    cost: float = 1.0             # costo stimato (unita' arbitrarie CPU)


class EngineKernel:
    """Esecutore DAG con cache per hash, budget e checkpoint."""

    def __init__(self, budget: float = 1e9):
        self.nodes: dict[str, Node] = {}
        self.cache: dict[str, Any] = {}        # hash -> valore
        self.node_hash: dict[str, str] = {}    # nome -> ultimo hash
        self.budget = budget
        self.stats = {"executed": 0, "cached": 0, "executed_names": [],
                      "cached_names": [], "cost_paid": 0.0, "cost_saved": 0.0}

    def add(self, node: Node) -> None:
        self.nodes[node.name] = node

    def _node_hash(self, name: str, seen: dict[str, str]) -> str:
        if name in seen:
            return seen[name]
        n = self.nodes[name]
        in_hashes = [self._node_hash(i, seen) for i in n.inputs]
        h = _hash([n.name, n.params, in_hashes])
        seen[name] = h
        return h

    def dirty_cost(self, target: str) -> float:
        """Costo dei soli nodi che andrebbero ricalcolati per `target`."""
        seen: dict[str, str] = {}
        total = 0.0
        stack = [target]
        visited = set()
        while stack:
            name = stack.pop()
            if name in visited:
                continue
            visited.add(name)
            h = self._node_hash(name, seen)
            if h not in self.cache:
                total += self.nodes[name].cost
                stack.extend(self.nodes[name].inputs)
        return total

    def run(self, target: str) -> Any:
        """Esegue il DAG fino a `target`, riusando la cache per hash."""
        cost = self.dirty_cost(target)
        if cost > self.budget:
            raise RuntimeError(
                f"budget superato: costo sporco {cost:.1f} > budget {self.budget:.1f}")
        seen: dict[str, str] = {}
        return self._eval(target, seen)

    def _eval(self, name: str, seen: dict[str, str]) -> Any:
        n = self.nodes[name]
        h = self._node_hash(name, seen)
        self.node_hash[name] = h
        if h in self.cache:
            self.stats["cached"] += 1
            self.stats["cached_names"].append(name)
            self.stats["cost_saved"] += n.cost
            return self.cache[h]
        args = [self._eval(i, seen) for i in n.inputs]
        value = n.fn(*args, **n.params)
        self.cache[h] = value
        self.stats["executed"] += 1
        self.stats["executed_names"].append(name)
        self.stats["cost_paid"] += n.cost
        return value

    def reset_stats(self) -> None:
        self.stats = {"executed": 0, "cached": 0, "executed_names": [],
                      "cached_names": [], "cost_paid": 0.0, "cost_saved": 0.0}

    # --- checkpoint / resume -------------------------------------------------
    def save_checkpoint(self, manifest_path: str, cache_path: str) -> None:
        """Salva manifest (atomico) + cache dei nodi statici su disco."""
        static_arrays = {}
        for name, node in self.nodes.items():
            h = self.node_hash.get(name)
            if node.static and h in self.cache and isinstance(self.cache[h], np.ndarray):
                static_arrays[h] = self.cache[h]
        np.savez_compressed(cache_path, **static_arrays)
        manifest = {"node_hash": self.node_hash,
                    "static_cached": sorted(static_arrays.keys()),
                    "stats": {k: v for k, v in self.stats.items()
                              if not k.endswith("_names")},
                    "saved_at": time.time()}
        tmp = manifest_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=1)
        os.replace(tmp, manifest_path)  # atomico: niente manifest a meta'

    def load_checkpoint(self, cache_path: str) -> int:
        """Ripristina la cache statica; ritorna quanti nodi sono gia' pronti."""
        if not os.path.exists(cache_path):
            return 0
        data = np.load(cache_path)
        for h in data.files:
            self.cache[h] = data[h]
        return len(data.files)


# --- gate monitor (stesse soglie del Monitor Qualita') -----------------------
SOGLIE = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
BENCHMARK = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}  # Mecha Cat


def metriche(img: np.ndarray) -> dict:
    """img float32 HxWx3 in [0,1]. Saturazione/dettaglio/contrasto monitor."""
    mx, mn = img.max(axis=2), img.min(axis=2)
    sat = float(np.mean(np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)))
    gray = img.mean(axis=2)
    dettaglio = float(np.mean(np.abs(np.diff(gray, axis=1))) +
                      np.mean(np.abs(np.diff(gray, axis=0)))) / 2.0
    contrasto = float(gray.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(dettaglio, 4),
            "contrasto": round(contrasto, 4)}


def gate(img: np.ndarray) -> dict:
    m = metriche(img)
    deboli = [k for k, v in SOGLIE.items() if m[k] < v]
    return {"metriche": m, "pass": not deboli, "assi_deboli": deboli,
            "benchmark_mecha_cat": BENCHMARK}
