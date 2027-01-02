#!/usr/bin/env python3
"""Proof Ottimizzazione1/50: riesegue ottimizzazione e verifica gate."""
import json, subprocess, sys
from pathlib import Path
here = Path(__file__).parent
subprocess.run([sys.executable, str(here / "ottimizzazione1.py")],
               check=True, capture_output=True)
g = json.loads((here / "gate.json").read_text())
assert g["pass"] and g["livello_proiettato_se_gate_passano"] >= 66.4
assert (here / "prima-dopo.png").stat().st_size > 10000
print("PROOF PASS", g["livello_attuale"], "->", g["livello_proiettato_se_gate_passano"])
