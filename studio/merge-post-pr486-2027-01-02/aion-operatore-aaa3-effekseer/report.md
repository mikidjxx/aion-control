# OperatoreAAA3 — Effekseer dentro AION

Integrazione dei meccanismi di Effekseer (editor particellare a nodi,
MIT, runtime Godot 4 / WebGL / WebGPU / Unity / Unreal — verificato con
ricerca web 2027-01-02) ricreati originalmente in AION, nessun codice o
asset copiato. Diverso da Particelle1-3 (motori particellari): qui c'è lo
strato di *authoring* stile editor, così gli effetti si compongono a nodi
e curve invece che a codice.

## Cosa è stato integrato (`effekseer_aion.py`)
- Grafo di nodi emettitori con parent e trigger temporali nel timeline
- FCurve con keyframe (size, alpha, raggio anello) con easing smooth/lineare
- Gradienti colore a stop, blend additivo, shape sprite / ring / trail
- Texture procedurali generate (flare, soft, spark) con UV-scroll dichiarato
- Parametri dinamici a runtime: scala, velocità, tinta (senza ri-authoring)
- Formato effetto `.aioneffect` JSON validato fail-closed con roundtrip
  (analogo concettuale del `.efkefc`, formato nostro)
- Runtime deterministico seedato, pool SoA, budget 64 strati (max 4096 vive),
  layer effetti a metà risoluzione con upscale morbido, protezione volti

## Preset (`effects/`)
- `ruggito_oro.aioneffect` — 6 nodi: anello shockwave, scintille a cono con
  trail, braci in salita, impatto sul petto del rivale, scie artiglio,
  alone bocca
- `teletrasporto_orbit.aioneffect` — vortice con forza tangenziale + anello
  base (per AION ORBIT)

## Proof misurata
24 frame nativi 24fps 540×960 (base SaltoQualita1 pingpong dichiarato),
audio synth sync ruggito 0,20s / impatto 0,62s a −14,03 LUFS misurati.
- Gate pixel soglie monitor PASS: saturazione 0,3945 (benchmark Mecha Cat
  0,337), dettaglio picco 0,0252 (soglia 0,025, benchmark pieno 0,0562 =
  44,8%), contrasto 0,1571 (0,155)
- Emesse 703 particelle, picco vive 529, determinismo verificato a doppia
  simulazione, motion 17,5, frozen 0, flash 0/s
- Iterazioni oneste: prima versione stamp per-particella in timeout su VM
  contesa (load ~14) → splat vettorizzato SoA a metà risoluzione; effetto
  inizialmente quasi invisibile → peso splat, size-curve e trail rafforzati
  e ri-misurati; tempo render da rimisurare a VM scarica (453 ms/frame in
  contesa)
- Invarianti: Aion sx 2,6m 1 dente oro, rivale dx 4,2m scala 1,615 solo
  occhio destro anatomico rosso, 1 megalodonte, niente testo

## Gap onesto
Monitor film-3D resta FAIL: VFX a nodi su plate mesh primitive, dettaglio
sotto metà benchmark, niente occlusione depth né distorsione vera.
Prossimo: export dei preset verso EffekseerForGodot4 / runtime WebGL sul PC
di Mirko (stessi nodi/curve, GPU vera), nodi agganciati a ossa/mani/morso
sui GLB v004, soft-particle con depth reale.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
registro + report + effetti `.aioneffect`, PNG/MP4/frame fuori repo.
Zero spend, niente carta, nessun merge eseguito.
