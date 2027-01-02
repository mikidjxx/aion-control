# Supervisore2 — audit GPUAlt, sito, tool

Media **53.0/100**, PASS 3/13. Zero spend, nessun merge.

| Agente | Score | Gate | Evidenza | Spinta obbligatoria |
|---|---:|---|---|---|
| GPUAlt1 TileReuse | 45 | FAIL | 8.87x ma sat 0.181, non pixel-exact | dirty tile <25%, sat>=0.30 benchmark, exact dirty |
| GPUAlt2 Cache pattern | 30 | INCOMPLETO | script senza gate/proof consegnati | eseguire, gate hit>=90% diff<6 sat>=0.30 |
| GPUAlt3 Interp+upscale | 40 | FAIL | 12x pixel ma 1.53s/frame CPU | <300ms/frame, PSNR interp>=26, RIFE PC |
| GPUAlt4 Swarm render | 30 | INCOMPLETO | script senza gate/proof | eseguire 4 shard, speedup>=2.5 pixel identico |
| GPUAlt5 LightVault | 35 | FAIL | 4.58x, MAE19.6 PSNR17.3 | bake 1/2, probe colore, speedup>=8 MAE<=8 |
| GPUAlt6 WebGPU PC | 75 | PASS* | gate10/10, fps veri solo PC Mirko | GLB v004+bake32 nel runner, fps reali PC |
| Sito1 navigazione | 55 | FAIL | #music/#raptor pagina vuota | fix view map + test route 22/22 |
| Sito2 import/publish | 50 | FAIL | caption persa, click morti | salva caption, handler prima guard, precheck |
| Sito3 design/mobile | 64 | CONDIZ. | mobile68 access64, 1.4MB | touch44px, testi>=13, contrasto AA, slim |
| Sito4 backend/sicurezza | 45 | FAIL | log URL, no rate limit, SSRF, CSP | redact log, rate limit, cap import, CSP |
| Tool batch1 | 80 | PASS | MediaPipe/RIFE/Rhubarb mergiati | face su driving umano, RIFE su PC |
| Tool gruppo A movim. | 85 | PASS | contatto 0.06px, mergiato | MediaPipe su silhouette, jerk -20% |
| Tool filtri correzione | 55 | FAIL | dettaglio x2 ma clipping 10.7->16.9% | clipping<=8%, sat su, preset soft |

## Ordini supervisore
1. GPUAlt2 e GPUAlt4: eseguire e consegnare gate+proof, script senza misura = FAIL.
2. GPUAlt1/3/5: velocità non basta, servono qualità benchmark (sat>=0.30, dettaglio>=0.025) e costi CPU reali bassi.
3. Sito: fix in un unico merge raggruppato con approvazione Mirko: route music/raptor, caption salvata, handler prima del guard, touch 44px, redact log, rate limit, cap import URL.
4. Tool filtri: clipping deve scendere, non salire; poi merge ogni 3 tool con approvazione.
5. Ogni proof passa gate pixel+semantico Monitor Mecha Cat prima di Mirko.
