# Tool-Install: 3 tool gratuiti integrati (merge raggruppato, NON mergiato)
Installati in ~/workspace/aion-tool-install/vendor (219MB, fuori repo), zero spend, niente carta.
1. OpenCV 4.10 (Apache-2.0): optical flow QA movimenti + CLAHE/sharpen finishing.
   Proof arena 17 frame: flow medio 1.526, 0 congelati, contrasto 72.55->78.52.
2. trimesh 5.2.6 (MIT): audit mesh + Laplacian smoothing forme.
   Aion 105 mesh/24552 tris, rivale 94/22856; smoothing disp media 0.012/0.065m.
3. pygltflib (MIT): audit/correzione GLB. Aion v003: 10 materiali, 5 animazioni, 1 skin,
   3 fattori PBR corretti (oro metal, pelo rough, occhio emissive), GLB copia salvato.
Gate PASS. Nel merge: modulo+requirements+gate+report. Fuori repo: vendor, GLB, PNG.
Gap onesto: tool veri e funzionanti, ma qualita' film-3D richiede sculpt/hero GPU; smoothing
forte sul rivale (0.065m) va dosato per non perdere silhouette.
