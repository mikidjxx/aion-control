# AngolazioniRiprese3 — angolazioni, riprese, inquadrature, scenari, prospettive

Modulo originale `angolazioni_riprese3.py`: libreria 8 shot (wide establishing,
low-angle hero, OTS rivale, ECU acting, high-angle arena, dutch tensione,
POV rivale, profilo sequenziale) con azimut/elevazione/distanza/FOV/movimento
e proiezione prospettica 1/Z. Proof: sequenza 4 shot (wide → low hero →
dutch → ECU), un movimento camera per shot (push-in), framing solver con
margini garantiti, orizzonte/profondità da elevazione, scala sfondo da FOV,
parallasse da azimut, roll dutch -4°.

## Gate misurato (36 frame nativi 12fps, output 540x960 24fps duplicazione dichiarata, audio loudnorm -14 LUFS, ffprobe 3,0s)
- Saturazione 0,5357 (benchmark Mecha Cat 0,337 PASS)
- Dettaglio 0,0061 (soglia monitor 0,025 FAIL, benchmark 0,0562)
- Contrasto 0,1345 (soglia 0,14 FAIL di poco, benchmark 0,155)
- Gate pixel FAIL; margine minimo soggetti 28,3px (>=24 PASS)
- Scala rivale/Aion 1,615; frozen 0; motion media 3,72
- Invarianti: Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m solo
  occhio destro anatomico rosso + cicatrice; 1 megalodonte; niente testo

Iterazioni oneste: v1 proiezione libera croppava i soggetti (margine -1269px)
bocciata a vista; framing solver corretto in 5 iterazioni fino a margine >=24px.

## Gap onesto
Monitor film-3D FAIL: proof 2.5D stilizzata, personaggi primitivi, negli shot
stretti Aion parzialmente dietro il rivale. La grammatica camera è il deliverable,
non il look. Prossimo: stessi 8 shot come preset camera Godot/Blender su GLB
v004 sculpt/strand con occlusione vera e margini verificati in scena.
Merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/MP4 fuori repo.
Zero spend, niente carta, nessun merge eseguito.
