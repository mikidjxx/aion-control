# PostProcessing1 — logiche app/software di post-processing dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
(numpy BSD + Pillow HPND); dalle app di riferimento sono replicate solo le
logiche generiche, nessun codice/asset proprietario copiato.

## Logiche integrate (modulo `post_processing.py`)
| App di riferimento | Logica replicata in AION |
|---|---|
| DaVinci Resolve | lift/gamma/gain, qualifier HSL, S-curve morbida, scopes/metriche, soft clipping |
| Nuke | lavoro in lineare float32, grade, glow screen, merge add |
| Blender Compositor | glare/bloom multi-scala, vignetta, distorsione lente (CA radiale) |
| Unreal / Unity | ACES filmic dosato, bloom soft-knee, chromatic aberration, film grain, vignette |
| After Effects | adjustment stack non distruttivo con bypass per nodo, preset JSON |
| FFmpeg | parita' eq/hue/unsharp/vignette/noise (riferimento) |

Stack 10 nodi in ordine da color pipeline professionale:
exposure_wb → lift_gamma_gain → qualifier_aion → contrast_curve → vibrance →
aces → bloom_halation → local_detail → chromatic_vignette → grain_dither.
Regola Mirko applicata: **64 micro-strati** (blend progressivo per nodo).
Qualifier AION: teal/ciano desaturato verso grigio-blu (via ciano), oro
criniera/cravatta boostato, rosso occhio destro anatomico rivale protetto.
Preset esportabile `preset-aion-post.json` con fingerprint hash.

App gratuite esterne (processo separato, non linkate): Blender/Natron/Olive
GPL, OpenColorIO BSD — non installate nella VM (verificato), il modulo interno
copre le logiche senza dipendenze nuove.

## Proof misurata (base SaltoQualita1, 12 frame nativi 12fps)
- Output 540×960 24fps (duplicazione dichiarata), audio originale, ffprobe 24 frame/1,0s
- Saturazione 0,3945 → **0,4794** (benchmark Mecha Cat 0,337)
- Dettaglio 0,0255 → **0,0344** (soglia monitor 0,025; benchmark pieno 0,0562 non raggiunto)
- Contrasto 0,1797 → **0,2305** (benchmark 0,155 — sopra, da dosare in scena)
- Clip alte 0,09% / basse 0,09% (limite 8%), luma 0,4522 → 0,4151
- Frozen 0, motion media 23,55
- **Gate pixel monitor: PASS**

Iterazione onesta: preset v1 bocciato da me (sat 0,743, luma crollata 0,27,
clip basse 7,35%, gorilla rosso bruciato) → v2 con ACES a mix 0,55, contrasto
e detail ridotti. VM contesa load 14–20: due run in timeout, render completato
con resume dei soli frame mancanti (`finalize.py`).

## Gap onesto
Monitor film-3D resta **FAIL**: e' post su base SDF, non crea sculpt/strand/
acting; dettaglio 0,0344 sotto benchmark pieno 0,0562 e contrasto/saturazione
sopra benchmark (look punchy da dosare quando le plate in scena migliorano).
Prossimo: applicare lo stack come passata obbligatoria pre-consegna con dosaggio
automatico verso benchmark (auto-grade da scopes), DOF da depth AOV e motion
blur da velocity pass quando disponibili. Nel merge raggruppato con
approvazione Mirko: `post_processing.py` + `proof.py` + `finalize.py` +
`gate.json` + `preset-aion-post.json` + report; proof/frame fuori repo.
