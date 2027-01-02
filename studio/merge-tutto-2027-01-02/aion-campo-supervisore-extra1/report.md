# CampoSupervisoreExtra1 audit

Media 56.8/100, PASS 3/16, verdetto FAIL film-3D.

- Grafica sculpt/strand: 62 FAIL — grad 0.0347 vs benchmark 0.0562; corpi blob
- Shader/materiali/luci: 68 FAIL — grad 43% benchmark; post non scena
- Acting/movimenti: 55 FAIL — margini/picchi e frozen da riverificare
- Ambienti/profondita: 52 FAIL — 2.5D, serve parallasse 3D vera
- Colori/filtri: 78 PASS pixel — sat/dettaglio ok; semantico FAIL
- Suoni/VFX: 35 FAIL — audio sync -14 LUFS non provato ovunque
- Librerie pattern: 58 FAIL — 2e12 ricette parametriche, applicare in scena
- Librerie movimenti: 30 FAIL — 62k combo ma proof frozen 102
- Librerie colori/suoni: 60 FAIL — 22k record parametrici, applicare scena
- GPUAlt TileReuse: 50 FAIL — 8.87x sat 0.181 dirty 39.7%
- GPUAlt Cache pattern: 65 FAIL — 4.39x hit 99.3% sat 0.251 diff 12.5
- GPUAlt Interp/upscale: 58 FAIL — 12x pixel PSNR 27.7 tempo CPU alto
- GPUAlt LightVault: 40 FAIL — 4.58x MAE 19.6 PSNR 17.3
- GPUAlt WebGPU PC: 75 PASS* — fps veri solo PC Mirko, GLB da portare
- Sito revisione: 50 FAIL — route/caption/click/touch/log/rate limit
- Tool filtri: 72 PASS pixel — dettaglio +76%, clipping da dosare

## Spinte
- dettaglio grad >=0.040 poi >=0.0562 senza rumore
- frozen=0 margini>=24px scala 1.615 identita arena
- audio sync -14 LUFS ogni proof
- librerie valide solo applicate Godot/Blender gate monitor
- GPUAlt senza GPU: dirty<25% sat>=0.30 diff<6 speedup>=8x MAE<=8
- sito unico merge fix approvazione Mirko
- nessuna proof salto se semantico FAIL
