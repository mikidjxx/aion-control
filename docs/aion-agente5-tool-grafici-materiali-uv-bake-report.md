# Agente5 — Tool grafici: preset materiali + pipeline UV/bake

**Gate PASS.** CPU leggera (Blender Cycles CPU, bake 256px, frame 360×640 4 sample), zero spend, login in coda non toccati, nessun merge.

## Tool costruito
- **Libreria preset 32/32 materiali** arena/personaggi/megalodonte (`aion-agente5-tool-grafici-preset-libreria.json`): Principled curato (roughness/metallic/sheen/transmission/emission) + ricetta procedurale Noise Object-coords → variazione colore, bump, applicata sopra i materiali v004 esistenti senza rompere le texture. Identità: dente oro metal 1.0/rough 0.24, occhio rosso rivale emission 3.5, lava emission 1.15, acqua turchese transmission 0.55, pelo rivale rough 0.95 bump 0.65, criniera oro metal 0.45 bump 0.45.
- **UV audit 32 mesh**: UV presenti ovunque ma tiling box-projection fuori 0-1 (area fino a 134, degeneri arena 20–32%). Errore trovato col gate: bake diretto = basalto nero. **Fix pipeline**: layer `BakeUV` smart-project 0-1 dedicato al bake, UV originale intatto per il tiling.
- **Bake reale 4 materiali** (diffuse procedurale → texture UV 256px): criniera oro std luminanza 0.172, lava 0.221, basalto 0.041, pelo rivale 0.016 — tutti con variazione vera, nessuno piatto/nero.
- **Frame proof** shot2 con preset applicati: scala rivale/Aion **1,615** esatta, Aion sinistra, personaggi ancorati alla piattaforma (corretto un mio offset Z che li faceva galleggiare; ridotta emission lava che bruciava gialla).

## File
- Script tool riusabile: `aion-agente5-tool-grafici-materiali-uv-bake.py`
- Libreria preset + audit UV: `aion-agente5-tool-grafici-preset-libreria.json`
- Gate: `aion-agente5-tool-grafici-gate.json`
- Bake: `aion-agente5-tool-grafici-bake-{aion_mane_gold,rival_fur_charcoal,arena_basalt,arena_lava}.png`
- Proof + contact: `aion-agente5-tool-grafici-proof-frame.png`, `aion-agente5-tool-grafici-contact.png`

## Gap onesto
Preset procedurali su mesh primitive v004: superfici più ricche e bakeabili per Godot/GLB, ma niente sculpt/shell fur/normal scolpite; Aion ancora tendente teal, occhio rosso poco leggibile a questa distanza, tribune scure. Prossimo: bake normal/roughness completi su tutti i 32 materiali a 512px sul PC di Mirko, preset applicati alla sorgente rig v003.
