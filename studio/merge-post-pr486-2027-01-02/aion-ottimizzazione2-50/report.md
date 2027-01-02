# Ottimizzazione2-50 — allocazione verso qualita' 66,4

- Baseline reale da barra crescita: **58.6/100**; target Mirko **66,4**.
- Allocatore greedy (rendimenti decrescenti, guadagno pesato/costo): **69 unita'**
  in **9 onde** anti-contesa (max 1 job pesante, RAM <=5200 MB)
  portano la **proiezione a 66.43/100**.
- Priorita' agli assi deboli che bloccano (forme 45, acting 52, ambienti 56),
  non a colori gia' forti: e' li' che ogni unita' rende di piu'.
- Forme / sculpt: 45 -> 58.3 (21 unita', contributo +2.93)
- Acting facce/mani: 52 -> 64.0 (19 unita', contributo +2.41)
- Ambienti / profondita': 56 -> 63.9 (11 unita', contributo +1.10)
- Movimenti / peso: 64 -> 68.1 (7 unita', contributo +0.58)
- Shader / materiali: 68 -> 70.5 (4 unita', contributo +0.30)
- Suoni / VFX: 62 -> 67.2 (7 unita', contributo +0.52)
- Colori: 76 -> 76.0 (0 unita', contributo +0.00)
- Regole dure fail-closed: niente_carta_spesa, youtube_diretto_pausa, everx_evitato, minimax_hunyuan_ue_vietati, kaggle_mai_pubblicabile, max_1_job_pesante, ram_max_5200mb, merge_raggruppati_ok_mirko, retry_solo_segmento_bocciato, dedup_fingerprint, 64_micro_strati.
- **Gap onesto:** proiezione di allocazione, non qualita' misurata. Livello vero
  resta 58.6/100 e monitor film-3D FAIL finche' forme/acting < 85.
  La salita a 66,4 va dimostrata con proof fusa unica + gate Monitor
  pixel/semantico + assi ri-misurati; se un asse rende meno del modello,
  l'allocatore riassegna le unita' restanti all'asse con margine migliore.
- Zero spend, niente carta, nessun merge, nessun sotto-agente.
  Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report+piano, PNG fuori repo.
