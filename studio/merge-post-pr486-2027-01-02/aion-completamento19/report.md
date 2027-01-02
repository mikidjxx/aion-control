# Completamento19-30 — percorso minimo credibile verso qualità >=64

## Stato reale
- Livello animazione barra aggiornata: **58.6/100** (target Mirko >= 64,
  margine sicuro usato nel piano 64.5).
- Assi prima: {'forme': 45, 'acting': 52, 'movimenti': 64, 'shader': 68, 'ambienti': 56, 'colori': 76, 'suoni_vfx': 62}. Colli di bottiglia: forme 45, acting 52,
  ambienti 56.
- Audit consegne `aion-*`: 268 cartelle, 153 complete
  4/4 (gate+report+script+prima/dopo), 115 incomplete da chiudere
  prima di aprire lavoro nuovo.

## Piano ottimizzato (ricerca esatta su sottoinsiemi)
Costo piano **395 minuti-macchina** contro 895 facendo tutti gli
interventi; livello proiettato **66.37** (tutti: 73.85).
Vincoli credibilità: forme>=55, acting>=60,
ambienti>=62 — il 64 non si raggiunge con sola cosmetica/post.

Interventi scelti (moduli già consegnati da fondere/applicare, non da zero):
- `fusione-gate-monitor` (20 min): chiudere fusione proof unica: gate+report+ri-valutazione Monitor
- `sculpt-teste-mani-strand` (180 min): sculpt teste/mani + shell strand su GLB v004 (mai subdivision mergiate)
- `fisica-ik-rig` (80 min): fisica Pymunk + IK foot-plant/grip agganciati al rig
- `particelle-fog-ssr-post` (70 min): particelle, volumetric fog, SSR e post 64 strati fusi nella proof
- `camera-angolazioni` (45 min): angolazioni/inquadrature/prospettive con margini e 1 movimento per shot

Assi dopo (proiezione): {'forme': 55, 'acting': 61, 'movimenti': 75, 'shader': 71, 'ambienti': 63, 'colori': 76, 'suoni_vfx': 72}.

Onde anti-contesa (max 1 pesante, RAM <= 5200 MB):
1. sculpt-teste-mani-strand, camera-angolazioni
2. fisica-ik-rig, particelle-fog-ssr-post, fusione-gate-monitor

## Gate
{
  "base_calibrata_su_barra_reale": true,
  "proiettato_sopra_target_64": true,
  "proiettato_sopra_margine_sicuro": true,
  "minimi_assi_deboli_rispettati": true,
  "piano_piu_economico_di_tutti": true,
  "onde_max_1_pesante": true,
  "onde_ram_entro_5200": true,
  "deterministico": true
}

## Gap onesto
Proiezione da modello calibrato sulla barra 58,6, non qualità misurata: il livello
sale davvero solo quando gli interventi sono applicati alla proof fusa e il Monitor
(pixel + semantico) ri-valuta forme/acting. Monitor film-3D resta **FAIL** finché
forme/acting < 85; 64 è la tappa intermedia verso 70 cartoon 3D credibile e 100 film-3D.
Zero spend, niente carta, nessun sotto-agente, nessun merge: moduli leggeri nel merge
raggruppato con approvazione Mirko, PNG/piano fuori repo.
