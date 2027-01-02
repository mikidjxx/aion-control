# MotoreMigliore2 — One-Pass Budget Engine

## Diagnosi (perche' il motore rende poco)
Non mancano tool: manca orchestrazione. Decine di passate/agenti ricalcolano ogni
frame intero (grade 64 strati iterativo, dettaglio, saturazione) contendendosi
4 vCPU / ~8GB RAM. Prova: la baseline a 540x960 e' andata in timeout a 300s
sotto contesa; a 270x480 impiega 53-71s per 12 frame.

## Soluzione: una sola passata con budget
1. **Gate proxy prima**: metriche su proxy 1/4 (0,07-0,19s/12 frame) boccia il
   debole PRIMA del render caro, asse debole nominato.
2. **LUT64 compilata**: i 64 micro-strati compilati una volta in LUT 256,
   stessa curva a costo quasi nullo invece di 64 passate float/frame.
3. **Plate cache + dirty tiles**: tile statici riusati, ricalcolo solo dove
   cambia davvero (soglia tarata: 0,004 riusa 2,4% ma PSNR 40,6dB;
   0,02 riusa 37,7% ma PSNR crolla a 24,2dB -> scelta 0,01, riuso 14,4%).
4. **Dettaglio adattivo**: unsharp multi-scala solo tile ad alto gradiente
   (1.141/1.728 tile), zone lisce intatte.
5. **Budget 64 strati per zona**: volti/mani 16, personaggi 14, VFX 10,
   pubblico 8, arena 8, cielo 8.
6. **Streaming 1 buffer + rendering serializzato**: niente copie full-frame
   per agente, un render caro alla volta, gli altri in coda (agente interno).

## Misure (12 frame v009, 270x480, VM contesa, 3 run)
- Baseline piena: 53,1 / 70,0 / 71,5 s
- One-Pass: 5,8 / 6,8 / 2,4 s -> speedup osservato 9,1x-30,3x;
  **valore prudente dichiarato: >=9x** (varianza da contesa VM)
- Fedelta' vs baseline: PSNR 37,9 dB, MAE 1,75/255 (soglia scelta)
- Saturazione 0,419 -> 0,567 (benchmark Mecha Cat 0,337: sopra, da dosare)
- Dettaglio 0,0193 -> 0,0292 (benchmark 0,0562: ancora sotto)
- Contrasto 0,152 -> 0,183 (benchmark 0,155: sopra)
- Motion 9,51, frozen 0, gate proxy 12/12
- Proof video 540x960 24fps 2,0s: upscale lanczos + pingpong da 12 nativi, dichiarati

## Gap onesto
Monitor semantico film-3D resta FAIL: mesh primitive, occhio rosso glow
eccessivo gia' nella sorgente v009, dettaglio meta' benchmark. Questa soluzione
libera budget CPU/RAM (il collo di bottiglia vero) da reinvestire in sculpt/
acting/hero; non inventa qualita' che la sorgente non ha.

## Prossimo passo
Agganciare One-Pass come passata unica obbligatoria prima della consegna
(gate proxy -> LUT -> dirty/adaptive -> gate monitor) e serializzare i render
cari tramite l'agente interno; merge raggruppato con approvazione Mirko:
script + gate + report, proof fuori repo.
