# Checklist merge runner D1/R2 — passo passo per Mirko

**Stato ora: NON fare login e NON creare niente.** Mirko ha rinviato i login.
Questa checklist si usa solo nel merge raggruppato approvato, insieme ad AION.
Zero spend: se Cloudflare chiede carta, piano a pagamento o upgrade, **fermati
e manda screenshot ad AION**. Non inserire carte.

Obiettivo finale: il sito aion-control ha una sezione `#runner`; il tuo PC
Windows apre la pagina, prende il job shot2, renderizza/encoda e ricarica
l'MP4. D1 conserva job/token/metadata, R2 conserva il video in quarantena QA.
Nessun video viene promosso senza gate QA.

## Nomi fissi da usare (copiali uguali)
- Database D1: `aion-runner`
- Binding D1 nel Worker: `RUNNER_DB`
- Bucket R2 privato: `aion-runner-quarantine`
- Binding R2 nel Worker: `RUNNER_R2`
- Job seed: `arena-shot2-benchmark-v1`
- Manifest SHA-256 atteso:
  `cf78567e65700b533ce1517246c3f8c71ceef78dcb320b5846d7fc0e432963e6`

## Fase 0 — Prima del merge (AION, senza login Mirko)
- [ ] Test locali verdi: store D1, seed shot2 idempotente, upload quarantena,
      token monouso, secondo uso rifiutato.
- [ ] Patch runner + store + routing pronte nel branch del merge raggruppato.
- [ ] Nessun segreto, token o ID inventato nel repo.
- [ ] Mirko approva il merge raggruppato (una sola approvazione per il gruppo).

## Fase 1 — Login Cloudflare (Mirko, solo quando lo decidiamo)
1. Apri Cloudflare dal browser del PC e fai login col tuo account.
2. Se compare richiesta di carta/piano a pagamento: **stop**, screenshot ad AION.
3. Controlla di essere nell'account che ospita `aion-control`.
4. Di' ad AION: "sono dentro Cloudflare". Da qui ti guido schermata per schermata;
   non creare risorse a caso prima che AION confermi la schermata.

## Fase 2 — Creare D1 (Mirko con guida AION)
1. In Cloudflare vai su **Workers & Pages → D1 SQL Database** (o **Storage & databases → D1**,
   il nome menu può variare: manda screenshot se non lo trovi).
2. **Create database**.
3. Nome esatto: `aion-runner`.
4. Crea solo se resta nel piano gratuito e non chiede carta.
5. Apri il database creato e copia l'**ID database** mostrato da Cloudflare.
6. Manda l'ID ad AION (l'ID non è una password; **non** mandare token API,
   password o codici di verifica in chat).

✅ Controllo: esiste D1 `aion-runner`, nessun costo attivato.

## Fase 3 — Creare R2 privato (Mirko con guida AION)
1. Vai su **R2 Object Storage**.
2. **Create bucket**.
3. Nome esatto: `aion-runner-quarantine`.
4. Lascia il bucket **privato**: niente accesso pubblico, niente dominio pubblico.
5. Se R2 chiede carta/upgrade per attivarsi: **stop**, screenshot ad AION.
   In quel caso il runner resta fail-closed (501) finché non decidiamo insieme;
   non si usa un bucket pubblico come scorciatoia.
6. Di' ad AION che il bucket esiste.

✅ Controllo: bucket privato `aion-runner-quarantine`, nessun file pubblico.

## Fase 4 — Collegare D1/R2 al Worker (AION nel merge)
AION inserisce nel Worker aion-control i binding reali:
- `RUNNER_DB` → D1 `aion-runner` (ID copiato in Fase 2)
- `RUNNER_R2` → bucket `aion-runner-quarantine`

Regole:
- KV non serve: D1 è l'autorità token (consume atomico). KV resta fuori.
- Nessun token API in repo/chat. Il login dashboard esistente resta l'auth.
- Se manca D1 o R2, gli endpoint runner rispondono 501 fail-closed:
  niente memoria volatile, niente upload accettati a metà.

## Fase 5 — Migrazione + seed shot2 (AION, dopo binding)
Ordine obbligatorio:
1. Applicare `seed/0001_runner_store.sql` (tabelle jobs/tokens/uploads).
2. Applicare `seed/0002_seed_job_shot2.sql` (job `arena-shot2-benchmark-v1`).
3. Il seed è idempotente: rieseguirlo non duplica e non resetta un job già
   in `qa_quarantine`/`promoted`/`rejected`.
4. Verificare in D1 con questa query:
   ```sql
   SELECT id, status, manifest_sha256 FROM runner_jobs
   WHERE id = 'arena-shot2-benchmark-v1';
   ```
   Atteso: una riga, `status = pending`, hash uguale a quello in alto.
5. Verificare che non esistano token seed:
   ```sql
   SELECT COUNT(*) AS token_seed FROM runner_tokens
   WHERE job_id = 'arena-shot2-benchmark-v1';
   ```
   Atteso prima del primo uso: `0`. Il token monouso nasce solo quando la
   pagina runner scarica il job e scade dopo 15 minuti.

## Fase 6 — Deploy e verifica sito (AION + Mirko)
- [ ] Merge raggruppato approvato e deploy Worker completato.
- [ ] Sito aion-control si apre e login dashboard funziona come prima.
- [ ] Sezione `#runner` visibile solo dopo login dashboard.
- [ ] `GET /api/runner/jobs` senza login → 401.
- [ ] Da loggato, lista job mostra `arena-shot2-benchmark-v1` pending.
- [ ] Nessun errore 501: se compare 501, manca binding D1 o R2; fermarsi e
      correggere binding, non riprovare upload a raffica.

## Fase 7 — Primo test sul PC di Mirko
1. PC Windows, Chrome o Edge aggiornato, apri aion-control e fai login dashboard.
2. Vai alla sezione `#runner`.
3. Premi benchmark: la pagina misura WebGPU/WebCodecs da sola.
4. Manda screenshot/report ad AION: modello GPU rilevato, encoder supportato,
   eventuali errori. Non installare niente e non scaricare programmi.
5. Solo dopo ok AION: avvia il job shot2 una volta.
6. A fine upload atteso: stato `qa_quarantine`. Non è ancora promosso.
7. AION scarica/verifica da R2, fa contact sheet e gate QA identità/scala/
   megalodonte/frozen/flash. Solo dopo QA: `promoted` o `rejected`.
8. Se QA boccia: si rigenera solo quel job/segmento, nuovo token, niente
   riuso del token vecchio (il secondo uso deve dare 401).

## Stop immediato se succede una di queste cose
- Cloudflare chiede carta, upgrade o costi: stop, screenshot.
- Il bucket risulta pubblico: stop, non caricare video.
- Hash manifest diverso da quello atteso: stop, non avviare il job.
- Token compare in URL, chat o screenshot: stop, token da invalidare.
- Upload accettato senza `qa_quarantine`: stop, bug da correggere.
- Secondo upload con lo stesso token riesce: stop, bug sicurezza.

## Rollback sicuro (se qualcosa va storto)
1. Disattivare route/binding runner nel Worker (il sito torna com'era).
2. Non cancellare subito D1/R2: prima AION verifica job/upload/quarantena.
3. Token pendenti scadono da soli entro 15 minuti.
4. Video in R2 restano privati in `runner-quarantine/...` finché AION non
   decide promozione o cancellazione con Mirko.
5. Nessun rollback deve toccare YouTube/TikTok/Instagram o Buffer.

## Cosa resta fuori da questa checklist
- Login Comfy/EverX/Inferless/AMD/Nebius/Lightning/Kaggle famiglia/Flow:
  rinviati da Mirko, conservati, non farli ora.
- Render film-3D vero: il primo job shot2 valida pipeline/benchmark; i modelli
  v003 e la qualità finale entrano dopo, con gate QA.
