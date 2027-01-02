# Supporto GPU alternativa — precisione 64 strati

Media 46.5/64. PASS produzione: GPUAlt4 SwarmRender, GPUAlt5 LightVault. FAIL: GPUAlt1 TileReuse, GPUAlt2 Cache pattern, GPUAlt3 Interp+upscale.

- **GPUAlt1 TileReuse 38/64** — pixel-exact vs full; errore: dirty 44.5% >25%, sat 0.178 <0.30; fix: tile 32px + dirty solo bbox movimento; grade sat>=0.30.
- **GPUAlt2 Cache pattern 34/64** — hit 99.3%; errore: diff 12.547 >6, sat 0.251 <0.30; fix: tolleranza cache per strato: volti exact, fondo lossy.
- **GPUAlt3 Interp+upscale 44/64** — PSNR 27.69dB SSIM 0.9398; errore: 1152ms/frame >300ms; fix: flusso mezza risoluzione + cache coppie; RIFE su PC.
- **GPUAlt4 SwarmRender 58/64** — SHA identico seriale/swarm; errore: speedup locale solo 1.5x; fix: shard Actions 8 vie per volume reale.
- **GPUAlt5 LightVault 57/64** — MAE 4.125/255 PSNR 29.76dB; errore: nessuno gate; scena campione; fix: applicare arena v008 + acting.
- **GPUAlt6 WebGPU PC 48/64** — gate codice 10/10; errore: fps veri non misurati: serve PC Mirko; fix: GLB v004+bake32 nel runner, misura Chrome/Edge.

Budget errore 64 strati: volti_mani 16, personaggi 14, vfx_poteri 10, pubblico 8, arena 8, cielo_fondo 8.

Verdetto: FAIL complessivo onesto: precisione alta solo Swarm/LightVault; TileReuse/Cache/Interp da correggere prima di dichiarare sostituzione GPU.
