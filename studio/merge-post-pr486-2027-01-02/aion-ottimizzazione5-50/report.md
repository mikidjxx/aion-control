# Ottimizzazione5-50 — verso qualita' 66,4
Allocatore greedy originale: guadagno pesato/costo, rendimenti decrescenti,
prerequisiti, dedup fingerprint, max 1 job pesante, RAM <= 5200 MB, 64 strati.
- Livello iniziale pesato ricalcolato: 57.74 (barra dichiara 58,6 con pesi suoi)
- Target Mirko: 66.4 — livello proiettato: **66.51**
- CPU totale stimata: 1315 min su VM 4 vCPU (job pesanti in serie)

## Ordine scelto
- LOD modelli 3D + Draco/meshopt (Forme/sculpt +2.75, 40min CPU, RAM 1400MB) -> livello 58.34
- retarget animazioni AAA + x-sheet (Acting +2.88, 55min CPU, RAM 1600MB) -> livello 58.86
- sculpt teste/mani topologia pulita (Forme/sculpt +7.32, 180min CPU, RAM 4200MB, pesante) -> livello 60.47
- camera angolazioni/prospettive gate (Ambienti +1.76, 35min CPU, RAM 1000MB) -> livello 60.74
- interno bocca/denti/occhio rosso (Acting +4.06, 90min CPU, RAM 2600MB, pesante) -> livello 61.47
- shapekey brow/jaw + blink sync (Acting +3.28, 60min CPU, RAM 1800MB) -> livello 62.06
- Recast-like folla pubblico navigazione (Ambienti +2.11, 50min CPU, RAM 1800MB) -> livello 62.38
- shell fur/strand criniera+pelo (Forme/sculpt +3.59, 120min CPU, RAM 3800MB, pesante) -> livello 63.17
- IK/cloth su GLB v004 in scena (Movimenti +2.52, 70min CPU, RAM 2400MB) -> livello 63.54
- texture AAA tileable 64 strati (Shader/materiali +1.6, 45min CPU, RAM 1900MB) -> livello 63.78
- fisica peso/contatto + recoil (Movimenti +1.67, 50min CPU, RAM 1600MB) -> livello 64.04
- particelle Effekseer-like + audio -14 LUFS (Suoni/VFX +3.42, 55min CPU, RAM 1700MB) -> livello 64.31
- governor motore cache/dirty-tile (Movimenti +0.95, 30min CPU, RAM 900MB) -> livello 64.45
- terrain/procedural arena Godot (Ambienti +4.01, 110min CPU, RAM 3600MB, pesante) -> livello 65.05
- fog/SSR/volumetriche in scena (Ambienti +2.53, 65min CPU, RAM 2200MB) -> livello 65.43
- fusione proof unica + gate Monitor (Acting +1.13, 45min CPU, RAM 2000MB) -> livello 65.64
- Jolt-like rigid body detriti/impatti (Movimenti +1.23, 45min CPU, RAM 1500MB) -> livello 65.82
- PBR/texture 64 strati su GLB (Shader/materiali +2.13, 80min CPU, RAM 3000MB, pesante) -> livello 66.14
- emissive lava/oro/occhio beat (Shader/materiali +1.13, 30min CPU, RAM 900MB) -> livello 66.31
- Voxel distruttibile piattaforma (Ambienti +1.34, 60min CPU, RAM 2400MB) -> livello 66.51

## Gap onesto
Proiezione di allocazione, NON qualita' misurata: il livello reale sale solo
quando la proof unica fusa passa gate Monitor pixel+semantico. Monitor
film-3D resta FAIL (forme/acting < 85). Zero spend, niente carta, nessun
merge: file leggeri nel merge raggruppato con approvazione Mirko, PNG fuori repo.
