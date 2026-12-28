# AION Studio — autonomia operativa (28 dicembre 2026)

Obiettivo: produrre cortometraggi animati originali 2.5D/cartoon a partire da un'idea, senza interventi manuali per le fasi creative e tecniche ordinarie. Nessun costo aggiuntivo; quote gratuite verificate; pubblicazione soltanto dopo l'approvazione dell'autore. Non confondere un test simulato con una produzione reale.

## Correzioni integrate
- PR #284: la mancanza di motori o revisori non esaurisce i tentativi del piano; episodi in corso non spariscono oltre lo storico di 30; creazione episodio/contatore storia atomica; rilascio del lease condizionato.
- PR #285: risultato di montaggio e consegna del video intero distinti; recupero del caricamento mancante sul worker Modal entro il limite dei tentativi; preservati asset degli episodi non conclusi.
- PR #286: riuso della bozza in attesa di giudizio, conteggio delle sole nuove versioni, tracciabilità e esclusione degli autori dal controllo indipendente.
- PR #287: fallback ZeroGPU → AI Horde quando la quota non permette di proseguire, solo per progetti compatibili e con Horde abilitato; persistenza dei lavori asincroni, supervisione visiva obbligatoria e ritratti scelti dall'autore rispettati. Il fallback usa descrizioni dei personaggi invece di immagini di riferimento; può quindi perdere coerenza visiva e non è consentito sui progetti che richiedono ritratti scelti.

- PR #288: recupero clip MP4 già salvate, fallback camera 2.5D sul workshop configurato per attese lunghe o storage bloccato; ripristino immagini mancanti.
- PR #289: verifica dei materiali prima della prenotazione Modal; ripresa della prima fase creativa incompleta, nessuna prenotazione per un render che non può partire.
- PR #290: recupero sotto pressione dello storage delle sole clip tracciate di film già pubblicati; non rimuovere film interi, clip di progetti in corso o in approvazione, né dati non riconosciuti.

## Criteri di completamento, in ordine
1. Creazione progetto da chat e dashboard: stesso ID, stessa idea, coda unica, idempotenza, checkpoint conservati e dashboard coerente.
2. Motori testuali: tutti gli adapter pronti e consentiti, selezione per ruolo, fallback entro quote D1 e stato diagnostico; nessun saldo pagato o provider non autorizzato.
3. Immagini: personaggi e stile coerenti, asset preservati, ogni scena con revisione indipendente, gestione attese e fallback; nessuna duplicazione dei job.
4. Movimento: preferenza per clip disponibili; recupero da quota/servizio non disponibile verso animazione 2.5D compatibile senza compromettere qualità o budget.
5. Audio: voci coerenti, soundtrack originale/fornita dall'autore, sincronizzazione, controlli misurabili; fallback locale CPU entro quota Modal.
6. Montaggio e storage: MP4 1080x1920, durata e audio misurati dal workshop, tutte le parti salvate e accessibili; mantenere i dati della produzione fino a consegna completa.
7. Approvazione: mostrare esattamente il file da approvare; mai pubblicare senza consenso; evitare invii duplicati quando il provider non risponde.
8. Prova end-to-end live: avviare un nuovo progetto dimostrativo, seguire ogni fase, verificare disponibilità di video e report, misurare risorse effettive e registrare risultati. I test CI non provano la disponibilità delle chiavi né il buon esito della produzione su Cloudflare/Modal.

## Dipendenze ancora da verificare live
- credenziali e contratti free, diagnostica e quote account di ciascun motore; Workers AI sul piano Paid resta disabilitato in assenza di guardia account-level;
- disponibilità ZeroGPU e volontari Horde; vision indipendente;
- invocazione e budget effettivo Modal; storage KV e integrità del file consegnato;
- stato delle connessioni di pubblicazione e approvazione dell'autore.
