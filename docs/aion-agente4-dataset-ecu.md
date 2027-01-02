# Agente 4 — Buchi dataset identità v2 colmati (2027-01-02)

## Aggiunti 4 record nativi dai turnaround (nessun upscale nel dataset)
- `aion_fighter/25_ecu_dente_oro.jpg` train, 280×280 nativi: volto ECU, **1 dente oro visibile**, criniera, iridi ambra. Caption dichiara solo questo.
- `aion_fighter/26_ecu_cravatta_gazzelle.jpg` train, 220×260 nativi: **silhouette gazzelle nere su cravatta oro visibili** (nei crop pose erano chevron, qui sono gazzelle vere dal turnaround frontale).
- `rival_gorilla/24_ecu_occhio.jpg` train, 288×360 nativi dal pannello dettaglio: **solo occhio destro anatomico rosso** (sinistra schermo), sinistro cicatrice chiusa, zanne.
- `rival_gorilla/25_turn_front_clean.jpg` val/hold-out, 400×730: frontale riparato — rosso tenue occhio sinistro anatomico spento (pixel rossastri tenui 55→17, glow 0), cicatrice tenue; dichiarato `repaired` nel manifest, non nativo pulito.

## Dataset aggiornato
- `aion-identity-dataset-v2-clean.zip` + manifest: **34 clean** (Aion 15 train/4 val, rivale 10 train/5 val), conteggi ricalcolati dai record, hash/caption verificati, zero `.pyc`.
- Caption visible-only: "gazelle" compare solo in ECU cravatta e frontale Aion 00 dove si vede.
- Guard anti-drift rieseguito: **9/9 PASS** (`aion-identity-dataset-v2-guard.json`): hash, conteggi, gazelle-only, rosso destro presente 94px glow, sinistro glow 0, ECU un solo cluster rosso 84px, hold-out mai train.
- Proof prima/dopo **senza testo**: `aion-identity-ecu-prima-dopo.png` (sopra drift due occhi/chevron, sotto ECU e frontale pulito). Prima versione proof bocciata da me: cicatrice disegnata troppo dritta e occhio ancora rossastro, corretta e riverificata.

## Nel merge raggruppato
Script `aion-agente4-dataset-ecu.py`, zip+manifest v2+ecu come unico dataset allenabile, guard JSON, proof ECU. Nessun push/merge da Agente 4.

## Gap onesto
ECU nativi ma piccoli (220–288px lato): colmano il buco identità, non sono materiale 768px. Frontale rivale è riparato a pixel, non rigenerato. Dataset ancora 2 sheet sorgente/personaggio, sfondo studio scuro costante: LoRA pubblicabile richiede più sorgenti e GPU commercial-allowed.
