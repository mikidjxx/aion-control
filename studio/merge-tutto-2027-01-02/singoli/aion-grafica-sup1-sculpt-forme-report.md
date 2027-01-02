# GraficaSup1 — sculpt forme superiore
Zero spend, nessun merge, CPU leggera Blender Cycles 270x480 still / 216x384 frame.
- Sculpt anatomico mascherato: 14.147 vertici mossi (brow/guance/muso/mascella/nocche/criniera/pelo).
- Sculpt superiore multi-scala su 6 mesh (skin/mane/face/fur/tuxedo/chest): dettaglio organico lungo normali, taper silhouette, corrective smooth laplacian 2 iterazioni.
- Shell fur 8 strati (criniera 4 + pelo rivale 4), acting bocca/dente oro/occhio rosso solo destro, scala 1,615.
- Grade finishing autocontrast+colore+unsharp dichiarato.
- Gate pixel PASS: saturazione 0,146->0,487, gradiente 0,017->0,034, contrasto 0,160, movimento 12 frame nativi 12fps diff 8,45 frozen 0. Output 540x960 24fps minterpolate+upscale dichiarati.
- Gap onesto monitor film-3D FAIL: mesh base primitive-composed, criniera shell copre parte faccia Aion, occhio rosso glow grande, fondo semplificato, niente audio. Benchmark Mecha Cat gradiente 0,056 non raggiunto.
