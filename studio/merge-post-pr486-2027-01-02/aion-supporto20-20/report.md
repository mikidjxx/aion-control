# Supporto20-20 — finire prima e meglio

Ultimo dei 20 agenti di supporto ordinati da Mirko (2027-01-02). Angolo:
**finisher** — non aggiunge lavoro, chiude quello aperto prima e meglio.
Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Come aiuta
- **Definition of Done 8 punti**: prima/dopo, gate, report, script,
  invarianti arena, gap onesto, merge-pack, zero spend. Senza, non è finita.
- **Audit reale cartelle agente** con azione di chiusura più economica
  (completare il pezzo mancante, mai redo intero).
- **Quasi-finite in testa** (bonus chiusura ×2) + colli di bottiglia
  forme 45 / ambienti 48 / acting 52, priorità 64 strati regola Mirko.
- **Help-pack per asse debole** con aiuto concreto già provato in AION,
  invarianti (Aion sx 2,6m 1 dente oro; rivale dx 4,2m scala 1,615 solo
  occhio destro anatomico rosso; 1 megalodonte; niente testo) e benchmark
  Mecha Cat (sat 0,337 / dettaglio 0,0562 / contrasto 0,155).
- **Onde anti-contesa**: max 1 job pesante, RAM ≤5.200 MB, riserva chat.
- **Dedup fingerprint** (duplicato = cache), **regole dure fail-closed**
  (carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan
  UE vietati, Kaggle mai pubblicabile), rescue proxy-gate al 5%, retry solo
  segmento bocciato max 3 poi escalation Mirko, merge raggruppati ~5 task.

## Proof misurata
Backlog 23 task (16 campi reali + 2 duplicati + 5 trappole):
pianificate 16 in 5 onde, duplicati cache 2, vietate bloccate 5/5,
RAM max onda 5.000/5.200 MB contro 18.700 MB naive (OOM/thrash),
tempo modello 2.002 → 340 min (speedup modello 5,89×, baseline
tutto-insieme con thrash: gonfiato, da rimisurare su coda reale),
merge 4 gruppi, piano deterministico. **Gate PASS.**

**Audit reale** su `your_files/aion-*`: 226 cartelle agente, complete
(gate+report+script+prima/dopo) 137, quasi 34, incomplete 55.
Manca più spesso: report 71, prima/dopo 68, gate 61, script 50.
Chiusura economica: completare solo il pezzo mancante delle 34 quasi
prima di aprire lavoro nuovo.

## Gap onesto
Supporto/chiusura di processo: ordina, sblocca e completa le consegne,
non crea sculpt/acting. Livello animazione resta 55,1/100, monitor
film-3D FAIL finché forme/acting <85. Speedup da modello dichiarato,
non da agenti veri misurati.

## Prossimo
Agganciare `pianifica()`/`audit_cartelle()` alla coda dell'agente
indipendente AION Core e sezione `#gestione`; bloccare al merge le
consegne senza DoD completo. Nel merge raggruppato con approvazione
Mirko: modulo + proof + gate + report, PNG/piano fuori repo.
