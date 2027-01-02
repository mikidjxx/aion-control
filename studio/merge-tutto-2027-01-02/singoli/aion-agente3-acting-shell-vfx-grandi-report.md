# Agente3 — acting facciale + shell fur + soggetti grandi + VFX

Benchmark Mecha Cat: soggetti 25-60% quadro, facce grandi recitanti, sat 0.337, grad 0.0562.
Proof: Aion ~57% altezza, rivale ~87% (sopra range, margini stretti), scala mondo 1.615 (2.6m vs 4.2m).
Acting: shapekey roar_jaw/brow_rage/cheek_puff + rage_brow/jaw_thrust/nostril_flare sincronizzati in controfase,
bocca aperta con lingua/denti/1 oro, brow animate, solo occhio destro rivale rosso pulsante, sinistro cicatrice.
Shell fur: criniera 7 strati, pelo rivale 6 strati, alpha a ciocche radice->punta.
VFX: 3 anelli ruggito oro espandenti, beam cono trasparente dall'occhio rosso ad Aion, 26 braci salenti,
fondale vulcano/crepe lava/stelle/pubblico. Camera push-in unico.
Render Cycles CPU leggera 216x384 1 sample+denoise, 9 frame nativi 12fps (fermato a 9/18: load VM 28),
output 540x960 24fps pingpong+minterpolate dichiarati 1.25s. Diff media 7.64, 0 congelati.
Gate pixel: sat dopo 0.335 ~ benchmark, contrasto 0.162 > benchmark 0.155, grad 0.0178 << 0.0562 FAIL dettaglio.
Monitor FAIL film-3D onesto: mesh primitive-composed, shell fur si legge appena, anelli grafici tipo bersaglio
coprono parte faccia Aion, acting props sopra mesh, niente megalodonte in questo crop stretto.
Zero spend, nessun merge. Nel merge raggruppato: script + gate + report.
