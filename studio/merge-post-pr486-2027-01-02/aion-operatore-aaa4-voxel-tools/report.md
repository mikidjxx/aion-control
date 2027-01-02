# OperatoreAAA4 — Voxel Tools dentro AION

Repo AAA segnalata da Mirko (screenshot 2027-01-02): **Voxel Tools** — mondi
scavabili e distruttibili. Meccanismi ricostruiti originalmente in AION
(`voxel_tools.py`, stdlib+numpy, nessun codice copiato). Riferimenti solo per
ruolo/licenza: Godot Voxel Tools (MIT), OpenVDB (MPL-2.0), formato .vox
MagicaVoxel pubblico.

## Cosa è integrato
- **Mondo sparso a chunk 8³**: dict voxel→materiale, dirty set per chunk.
- **Pennelli SDF sferici** add/subtract: scavo e costruzione veri.
- **Face culling**: solo facce verso aria.
- **Greedy meshing** facce superiori: run contigui stesso materiale fusi.
- **Remesh solo chunk sporchi**: la distruzione non rimesha il mondo.
- **Ricetta seed + hash**: arena rigenerabile deterministicamente.
- 7 materiali: basalto, roccia, lava emissiva pulsante, acqua turchese
  animata, anello oro, cenere, cristallo.

## Proof (3 s, 540×960, 36 frame nativi 12 fps → 24 fps duplicazione dichiarata)
Arena vulcano voxel: piattaforma, fossato turchese con esattamente
1 megalodonte (pinna), anello oro, lava, cristalli. Aion sinistra 2,6 m
(1 dente oro, cravatta oro), rivale destra 4,2 m scala 1,615 (solo occhio
destro anatomico rosso, cicatrice sinistra). A t=1,0 s lo slam del rivale
**scava un cratere voxel** con 80 detriti volanti e shockwave; da t=2,0 s
**ricostruzione progressiva** dal basso. Unico push-in, niente testo.
Audio synth sync (boom+schegge allo slam, arpeggio oro in ricostruzione)
**−14,12 LUFS misurati**, true peak −0,33 dB.

## Gate misurato
- Voxel arena **7.780**; facce naive 46.680 → esposte **7.940** (culling −83,0%)
- Greedy top: 2.205 facce → **1.135 quad** (−48,5%)
- Slam scava **239 voxel**, ricostruiti **239/239**
- Remesh scavo: **5 chunk sporchi su 55 (9,1%)**, 675 facce invece del mondo intero
- Pixel dopo: saturazione **0,547** (benchmark Mecha Cat 0,337 PASS),
  contrasto **0,1635** (0,155 PASS), dettaglio **0,0224** (soglia monitor
  0,025 FAIL di poco, benchmark pieno 0,0562 lontano) → **gate pixel FAIL**
- Motion medio 10,31, **frozen 0**; iterazioni: dettaglio 0,0085 → 0,0224
  con zoom, micro-dettaglio superficie in scena e braci (niente grana post)

## Gap onesto
**Monitor film-3D FAIL, livello resta 55,1/100.** Il mondo voxel è vero,
distruttibile e misurato, ma i personaggi sopra sono stilizzati piatti
(niente sculpt/skinning/strand) e il look è isometrico da gioco, non
cartoon 3D cinematografico. Voxel utile in AION per: ambienti distruttibili
arena, set che si rompono ai colpi, ricostruzione magica, previs rapida di
livelli — non come stile finale dei personaggi.

## Prossimo passo
Agganciare `VoxelWorld` alla scena Godot/Blender: chunk come mesh istanziate
con materiali PBR AION, brush guidati dai beat (slam/morso/ruggito),
detriti con fisica Pymunk già integrata, export .vox/OBJ per scambio.
Nel merge raggruppato con approvazione Mirko: `voxel_tools.py` + `proof.py`
+ `gate.json` + `report.md`; PNG/MP4 fuori repo. Zero spend, niente carta,
nessun merge eseguito.
