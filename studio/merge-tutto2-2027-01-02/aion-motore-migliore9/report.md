# MotoreMigliore9 — far funzionare meglio il motore

## Diagnosi
Il motore non e' debole per mancanza di moduli: e' debole perche' i moduli
sono scollegati. Ogni proof ri-renderizza tutto da zero, gli errori di
identita'/scala/camera si scoprono a fine pipeline, e sotto contesa VM
(load 10.96, RAM libera 1132 MB) i render
pesanti paralleli vanno in OOM. Piu' agenti senza un compilatore comune
moltiplicano il lavoro sprecato, non la qualita'.

## Soluzione: AION Shot Compiler unico
1. **Contratto shot dichiarativo + validazione fail-fast** — invarianti
   Aion sx 2,6m / rivale dx 4,2m scala 1,615, 1 megalodonte, 1 dente oro,
   solo occhio destro rivale rosso, niente testo, 1 movimento camera,
   margini >=24px, audio -14 LUFS: controllati PRIMA del render.
2. **DAG incrementale con cache per hash di contenuto** — run identico
   0 nodi rieseguiti; cambiare la vignetta riesegue 2 nodi su 7;
   cambiare il seed VFX 3 su 7. Dirty-propagation, non re-render totale.
3. **Budget precisione 64 micro-strati** per zona (regola Mirko 64, non 7):
   {'faces_hands': 16, 'characters': 14, 'vfx': 10, 'crowd': 8, 'arena': 8, 'sky': 8} = 64 esatti.
4. **Guardia risorse** — legge load/RAM reali, sotto contesa seriale +
   proxy preview, stage pesanti mai in parallelo (regola anti-OOM).
   Decisione in questa proof: serial+proxy-preview, workers 1.

## Misure (proof su frame arena reale 270x480)
- Run1 compiler: 7 nodi, 0.872s
- Run2 identico: 0 nodi eseguiti, 7 da cache, 0.0007s
- Cambio vignetta: eseguiti ['composite', 'metrics']
- Cambio seed braci: eseguiti ['embers', 'composite', 'metrics']
- Pixel compiler vs naive: MAE 0.0 (identici, zero perdita qualita')
- Shot invalido (2 megalodonti, rivale a sinistra, scala errata, testo):
  compiler lo respinge in 0.0ms con 0 nodi;
  baseline naive spreca 7 nodi e 1.313s prima di accorgersene
- Output gate pixel: saturazione 0.5911, dettaglio 0.035,
  contrasto 0.1935 (benchmark Mecha Cat 0,337 / 0,0562 / 0,155)
- Manifest deterministico: hash 5e8cad3486141895 identico tra run

## Gate: PASS 10/10

## Gap onesto
E' il sistema nervoso del motore, non il muscolo: non crea sculpt, rig o
acting nuovi. Monitor semantico film-3D resta FAIL finche' le plate sono
mesh primitive. Il valore: ogni modulo esistente (Godot, Blender, Flow,
filtri 64, VFX, librerie) diventa un nodo dello stesso DAG con contratto
e cache, quindi il lavoro degli agenti si compone invece di ricominciare.
Prossimo passo: registrare gli stage reali come nodi, cache su disco
content-addressed, coda dell'agente indipendente che legge il manifest.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report.
