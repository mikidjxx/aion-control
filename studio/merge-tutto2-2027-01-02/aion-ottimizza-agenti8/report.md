# OttimizzaAgenti8 — pair optimizer per gli altri agenti

Ruolo: aiutare gli altri agenti a lavorare meglio, non sostituirli e non
aggiungere un altro coordinatore generico.

## Meccanismi
1. **Contesto mirato per campo**: invece di incollare tutto il registro AION a
   ogni agente, ogni campo riceve solo le sezioni utili (identita, benchmark,
   VM, camera, acting, VFX, audio, librerie, GPU-alt, sito, tool, regole).
2. **Lint + riparazione brief**: clausole obbligatorie mancanti aggiunte in
   automatico (non sotto-agenti, proof, gate, zero spend, italiano, gap onesto).
3. **Dedup semantico leggero** (Jaccard token, soglia 0,90): duplicati eliminati,
   varianti vere preservate. Prima iterazione soglia 0,72 bocciata: cancellava
   varianti legittime (26 duplicati falsi), corretta.
4. **Onde anti-contesa**: max 1 job pesante per onda, leggeri intorno,
   dipendenze rispettate: niente OOM da render paralleli sulla VM 4 vCPU.
5. **Aiutante complementare per campo** (grafica3d<->dettagli, effetti<->audio,
   applicazioni3d<->rendering, anime<->acting) e **rescue** per agente bloccato:
   checkpoint + proxy 1/4 + scope ridotto + review asse debole dell'aiutante.
6. **Gate proxy presto**: la proof debole si scopre al 12% del costo e si
   rigenera solo il segmento bocciato, non tutto a render finito.

## Proof misurata (backlog 40 task, campi reali attivi, simulazione dichiarata)
- Duplicati eliminati: 6/6; task tenuti 34
- Contesto: -70,4% caratteri vs registro intero a tutti
- Clausole brief riparate: 144; brief completi 34/34
- CPU stimata baseline 2640,6 min -> ottimizzato 1019,2 min, speedup 2,59x
  (modello: contesa pesanti paralleli + rifacimento deboli a costo pieno
  contro onde serializzate + proxy al 12%)
- Onde 10, max pesanti/onda 1, invarianti AION preservati, piano deterministico

## Gap onesto
Simulazione calibrata su backlog costruito, non misura su agenti veri in
produzione: speedup da rimisurare agganciando contesto mirato, lint e onde
alla coda dell'agente indipendente AION Core e alla sezione #gestione.
Ottimizza come lavorano gli agenti, non crea sculpt/acting: monitor
semantico film-3D resta FAIL finche le plate sono mesh primitive.
Zero spend, niente carta, nessun merge (merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/JSON fuori repo).
