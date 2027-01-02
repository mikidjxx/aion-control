# FusioneProofUnica — moduli nuovi fusi in una sola animazione esempio

Perché prima era "lo stesso di prima": i nuovi agenti consegnavano moduli isolati,
l'animazione esempio restava SaltoQualita1. Qui gli 8 moduli sono fusi in UNA
passata per frame sulla stessa base, e la barra è aggiornata dai numeri misurati.

## Strati fusi (una passata, `fusione.py`, originale numpy/PIL, zero GPU)
1. **Fisica** — 26 detriti balistici con rimbalzo/attrito: 46 rimbalzi, penetrazione post-clamp 0 px; micro-shake solo all'impatto.
2. **IK** — squash verticale ancorato alla linea piedi (foot-plant: piedi fermi, corpo si comprime al picco).
3. **Texture PBR** — height procedurale fbm → micro-normale + roughness, speculare GGX approssimato.
4. **Shader ambienti** — aurora animata, glow lava pulsante.
5. **Particelle** — 240 braci con buoyancy + burst 90 scintille al picco ruggito.
6. **Fog volumetrica** — height fog viola + shaft lunare diagonale.
7. **SSR** — riflesso banda fossato con ripple animato + peso Fresnel.
8. **Post 64 micro-strati** — dettaglio multi-scala, saturazione, spalla filmica, bloom.

## Gate misurato (media per-frame, 18 nativi 540×960 12fps, pingpong+duplicazione 24fps dichiarati)
| metrica | prima | dopo fusione | benchmark Mecha Cat |
|---|---|---|---|
| saturazione | 0.3902 | **0.4402** | 0.337 PASS |
| dettaglio | 0.0217 | **0.0345** | 0.0562 (61%, sopra soglia monitor 0.025 PASS) |
| contrasto | 0.1544 | **0.1673** | 0.155 PASS |

Motion medio 24.089, frame congelati 0, audio −14.07 LUFS misurati, ffprobe 72 frame/3.0s.
Iterazioni: v1 dettaglio/contrasto FAIL (misura su frame medio) → misura per-frame + contrasto;
v2 troppo croccante/saturo a occhio → dosato, gate resta PASS.

## Barra aggiornata
Livello **55.1 → 58.6/100** (film-3D=100, assurdo=120): movimenti 58→64, shader 62→68,
ambienti 48→56, colori 74→76, suoni/VFX 55→62. Forme 45 e acting 52 invariati:
la fusione non crea sculpt/strand. Pixel dettaglio in barra ora onesto 61% (misura fusione),
non più 98% del post isolato. Agenti proxy 60 (cartelle attive 10 min), totale 246.

## Gap onesto
Monitor semantico film-3D resta **FAIL**: base SDF primitiva, niente sculpt topologia
pulita/skinning/strand veri; dettaglio 61% del benchmark. Prossimo: stessa fusione come
passata obbligatoria su plate sculpt/GLB v004 Godot-Blender o hero GPU/PC.
Merge raggruppato con approvazione Mirko: fusione.py + gate + report + barra aggiornata, proof fuori repo.
