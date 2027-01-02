# Agente 2 — Pubblico mostruoso + lava + cielo arena Godot

Salto visibile rispetto all'arena v004 vuota (tribune scure, cielo vuoto):
ora la scena è piena e leggibile in ogni frame. Godot 4.8 llvmpipe, 3 pass
beauty/id/depth sincronizzati, 540×960, 12fps, 17 frame, 1,42s, shot3 morso.
Login Mirko non toccati, zero spend, nessun merge.

## Tool grafici aggiunti (originali, riusabili nel motore)
- **Pubblico mostruoso**: builder procedurale 51 mostri in 3 file tribuna
  (15/17/19, arco lontano), corpi arrotondati, pancia chiara, corna, occhi
  emissive (1 ciclope ogni 4), palette 6 colori, bob saltellante sfasato e
  braccio che ondeggia. Mesh/materiali condivisi = leggero su CPU.
- **Lava**: shader originale noise animato (uniform phase deterministica,
  niente TIME) su anello piattaforma, 16 crepe radiali, caldere e colate
  vulcani; 36 braci emissive che salgono; 3 luci arancio tremolanti.
- **Cielo**: ProceduralSkyMaterial tramonto viola→arancio, 2 vulcani lontani
  con colate lava, luna emissive, 14 nuvole piatte cartoon, 46 stelle.
- Camera interna fov62 rialzata: pubblico/cielo/lava in quadro senza
  occludere i soggetti. Ombre sole disattivate (contatto ancorato resta):
  render CPU molto più leggero.

## Errori corretti iterando
- Import GLB mancante nel nuovo progetto (frame 0) → cache .godot copiata.
- Prima passata: lava barre rosse enormi in primo piano, corna triangolo
  bianche, luna sparata, braci palline gialle → anello arretrato/assottigliato,
  shader lava più scuro, corna piccole, luna/braci attenuate, pubblico alzato
  sopra il bordo tribuna e ingrandito ×1,45.

## Gate pixel id-map: 10/10 PASS, exit 0
- Pubblico id7 min **11,7%** del frame; lava id8 min **4,4%**; cielo id9
  min 4,4%; arena id6 min 38,5%.
- Asse Aion sx/rivale dx ogni frame; megalodonte unico presente ogni frame;
  pubblico sopra i personaggi; margini picco ok.
- Motion mean diff 10,74, min 8,67, 0 frame congelati. ffprobe 3/3 validi.

## File
- `aion-agente2-pubblico-lava-cielo-{beauty,id,depth}.mp4`
- `aion-agente2-pubblico-lava-cielo-prima-dopo.png` (arena vuota vs piena)
- `aion-agente2-pubblico-lava-cielo-contact.png`
- `aion-agente2-pubblico-lava-cielo-gate.json` + `-gate.py`
- Progetto: `aion-agente2-pubblico-lava-cielo/` (main.gd builder riusabili)

## Nel merge raggruppato (ogni ~5 task, non mergiato da me)
Builder pubblico/lava/cielo in main.gd come tool grafici del motore +
gate/report; proof video fuori repo.

## Gap onesto
Salto visibile vero (arena viva vs vuota), ma non film-3D: mostri semplici
stile peluche colorato, bordo tribuna nero taglia il pubblico a metà,
crepe lava ancora geometriche, Aion v003 troppo ciano, depth per-oggetto.
Prossimo: varianti mostri (denti/code/ali), shader lava con displacement,
rig v004 corretti, hero Wan/LTX dopo i login.
