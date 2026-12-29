# Budget Guardian: modalità Cloudflare Paid

Per usare la modalità protetta impostare AION_CLOUDFLARE_PLAN=paid nel Worker. AION non può garantire un importo di fattura: i limiti Cloudflare sono a livello account, la telemetria interna non comprende l'intero conto, il sistema di metering e i blocchi possono essere in ritardo.

- CPU: ceiling del Worker 100 ms/invocazione; arresto dei carichi misurati al limite stimato di 24 milioni di ms. Non è CPU fatturata.
- Richieste: 8 milioni di invocazioni registrate come soglia prudenziale, non il totale delle richieste Cloudflare. Le richieste esterne possono essere fatturate anche se l'app rifiuta il lavoro.
- D1: 20 miliardi letture, 40 milioni scritture, più pacing giornaliero all'80%.
- Finestra 32 date UTC: include qualunque periodo di fatturazione mensile fino a 31 giorni con date parziali; non prova quando il conto effettivo si rinnova.
- Storage: size_after in byte del database D1 collegato, rilevato sulla query di ammissione; arresto a 4.000.000.000 byte. Non misura altri database o lo storage di altri prodotti; non elimina automaticamente dati.
- In Paid: i cron e le API operative si fermano se una soglia è raggiunta oppure se la telemetria D1 necessaria non è disponibile. Le esecuzioni concorrenti possono terminare prima del blocco. Le richieste API rifiutate non scrivono una riga di contabilità; le invocazioni e le letture di ammissione sono comunque possibili.
- Health pubblico: solo liveness, senza query D1 in Paid. Monitor /api/budget: lettura leggera autenticata; anche in pausa restituisce stato e misure (nessun segreto).
- Workers AI resta disabilitato in Paid fino alla verifica della quota neuronale di account. I provider esterni devono essere gratuiti e verificati singolarmente.

In Cloudflare > Billing > Spend Management mantenere il limite Workers minimo positivo consentito (se compatibile con le altre app). Il limite non include D1, Workers AI, altri prodotti, il canone o eventuali tasse; non è un tetto garantito alla fattura. Controllare Billable Usage e D1 Metrics. Fonti: https://developers.cloudflare.com/billing/manage/spend-management/ , https://developers.cloudflare.com/workers/platform/pricing/ , https://developers.cloudflare.com/d1/worker-api/return-object/ .

Non aumentare limiti, attivare account a pagamento o ripristinare Workers AI senza autorizzazione di Master e telemetria verificata.

