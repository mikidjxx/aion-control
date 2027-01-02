# CampoToolExtra2 — 3 tool mancanti installati, gate PASS, zero spend, nessun merge

Installati leggeri (quota workspace piena: colour-science/scikit-image falliti ENOSPC, riprovare dopo pulizia):
1. **imageio 2.39.0** (BSD-2) — I/O frame/video/gif motore. Proof: gif 24 frame arena, motion 0,963, 0 frozen.
2. **svgwrite** (MIT) — pattern/layout SVG scalabili. Proof: pattern-arena.svg anelli lava.
3. **mido** (MIT) — cue MIDI musica/suoni sync. Proof: cue-arena.mid 5 note slam/roar/bite.

Install riproducibile: `pip install --target <vendor> --no-deps imageio svgwrite mido` (vendor temporaneo /tmp/aion-x2 per quota; spostare in workspace dopo pulizia spazio).

Gate: PASS (24 frame, 0 frozen, gif/svg/midi ok). Gap onesto: proof schematica, tool di supporto pipeline, non salto film-3D. Merge ogni 3 tool con approvazione Mirko: proof.py + gate.json + report.md + requirements.
