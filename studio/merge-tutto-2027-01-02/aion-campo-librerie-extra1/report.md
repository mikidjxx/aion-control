# CampoLibrerieExtra1 — librerie esponenziali extra

## Risultato

- **20 assi componibili** e **274 opzioni** originali AION: ambiente, geometria arena, cielo/meteo, pubblico, acqua, lava, foreground, profondita', luci, palette, materiali, pelo shell/strand, posa, faccia, mani/grip, peso/movimento, camera, VFX e transizione/audio.
- Spazio generabile da seed: **40.414.648.846.604.304.384.000 ricette**, contro 2.038.431.744.000 di LibrerieExp1: crescita **×19.826.343.936**.
- Campione materializzato: **4.096 ricette uniche**, copertura di ogni opzione, diversita' media coppie **0.9311**, generazione deterministica verificata con hash.
- Ogni ricetta porta controlli normalizzati per il motore, QA richiesta e riferimento al profilo invarianti arena `arena_v1` definito nel catalogo: Aion sinistra 2,6 m, rivale destra 4,2 m, scala 1,615, esattamente 1 megalodonte, 1 dente oro, solo occhio destro rivale rosso, sinistro mancante/cicatrice, niente testo in scena, 1 movimento camera, flash max 3/s, audio target -14 LUFS.
- Gate libreria: **PASS**. Metriche proof: saturazione 0.611, dettaglio gradiente 0.0482, contrasto 0.1881.

## File

- `prima-dopo-librerie-extra1.png` — confronto prima/dopo e 12 ricette campione.
- `catalogo-librerie-extra1.json` — assi, opzioni, target motore e controlli.
- `campione-4096-ricette-extra1.json` — campione verificato, una ricetta per riga.
- `genera_librerie_extra1.py` — generatore deterministico riproducibile.
- `gate.json` — controlli e hash.

## Gap onesto / prossimo passo

Questa espansione e' **infrastruttura**, non un salto film-3D: la proof e' schematica e i numeri combinatori da soli non migliorano la qualita' visibile. Prossimo passo: collegare il catalogo ai layout reali Godot/Blender, applicare ricette selezionate in scena e farle passare dal gate Monitor benchmark Mecha Cat. Nessun merge eseguito; zero spend.
