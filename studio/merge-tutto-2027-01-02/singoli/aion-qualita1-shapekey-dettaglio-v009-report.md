# Qualità1 v009 — shapekey mesh scolpita + acting + dettaglio superficie

Benchmark Mecha Cat, monitor FAIL dettaglio (v008 gradiente 0,013): risposta v009, non film-3D.

- **8 shapekey veri** sulla mesh scolpita (Basis = sculpt neutro): Aion `roar_jaw` 482 vertici, `brow_rage` 360, `cheek_puff` 314, `mane_flare` 2.249; rivale `rage_brow` 374, `jaw_thrust` 506, `nostril_flare` 253, `fur_bristle` 5.394. Animati in controfase ruggito/rage sui 12 frame, sincronizzati con mascella prop e occhio rosso pulsante.
- **Dettaglio superficie su 19 materiali**: noise detail 6 + bump, voronoi micro su pelle/face, roughness variation da ramp, variazione albedo macchie/pelo (spenta nel prima via value node, accesa nel dopo). Parametri per classe: pelo/criniera scale 34, pelle 22, oro 16, occhi 10.
- **Fondale dettagliato 129 oggetti**: parete cielo noise viola + crepe lava voronoi emissive, 3 vulcani, luna, 70 stelle, pubblico mostruoso colorato 3 file. Nascosto nel prima, visibile nel dopo.
- Shell fur 9 strati (criniera 5, pelo rivale 4), sculpt anatomico 14.147 vertici, camera stretta stessa prima/dopo, scala 1,615 esatta, Aion sx 2,6m rivale dx 4,2m, 1 dente oro, solo occhio destro anatomico rosso, sinistro cicatrice.
- Movimento: 12 frame nativi 216x384 12fps Cycles 1 sample+denoise, output 540x960 24fps duplicazione dichiarata 1s, diff media 5,323, **0 congelati**. Still 360x640 2 sample. CPU leggera threads=1, zero spend, login non toccati, nessun merge.
- Finishing grade dichiarata su dopo+frame: contrasto 1.22, saturazione 1.08, luminosità 0.97.

## Gate monitor ufficiale (gate-benchmark.py)
- Prima: sat 0,3496, **gradiente 0,0186 FAIL**, contrasto 0,1138 FAIL.
- Dopo: sat **0,4203**, **gradiente 0,039 PASS** (soglia 0,025; frame Mecha Cat 0,0337), contrasto **0,149 PASS** (soglia 0,14). **3/3 assi pixel PASS**, prima volta per una proof Qualità1.
- Errori corretti iterando: crepe fondale effetto giraffa dominate (scale/emission ridotte), dopo slavato (luci key/fill/world ribilanciate + grade), bump invisibile a 2 sample+denoise (aggiunta variazione albedo visibile), Aion teal desaturato, mane flare eccessivo ridotto.

## Gap onesto
PASS pixel non è salto film-3D: mesh primitive sotto gli shapekey, acting facciale ancora prop aggiunti sopra (denti/brow/occhi), criniera shell a blocchi copre lati faccia, fondale crepe ancora grafico, niente subdivision per RAM, audio assente. Monitor semantico resta FAIL. Prossimo: topologia pulita sculpt vero o hero Wan/LTX/PC Mirko, shell solo dietro testa, audio sync -14 LUFS.
Nel merge raggruppato: script v009 + gate + report come tool shapekey/dettaglio motore; proof fuori repo.
