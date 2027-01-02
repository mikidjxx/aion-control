#!/usr/bin/env python3
import json
from pathlib import Path
import verifica_premerge2

verifica_premerge2.main()
gate = json.loads((Path(__file__).parent / "gate.json").read_text(encoding="utf-8"))
assert gate["candidate_dopo_merge"] > 0
assert gate["gate_json_bad"] == 0, gate
assert gate["python_bad"] == 0, gate
assert gate["possibili_segreti"] == 0, gate
assert gate["pronte_merge"] + gate["bloccate"] == gate["candidate_dopo_merge"]
print("PROOF PASS", gate["pronte_merge"], "pronte,", gate["bloccate"], "bloccate")
