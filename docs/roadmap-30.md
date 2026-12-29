# Roadmap delle 30 priorità

Il piano è quello di Master del 23 dicembre 2026. Lo stato non è scritto qui: la pagina "Roadmap" del cruscotto lo ricava dal registro a ogni lettura (`src/roadmap.mjs`, `/api/roadmap`).

| Stato | Significato |
|---|---|
| Funziona | Attivo. Se il punto richiede una misura, la misura c'è |
| In corso | Manca ancora qualcosa, indicato nel punto |
| Aspetta te | Il prossimo passo è una decisione o una firma di Master |
| In pausa | Fermato da Master, riparte solo se lo chiede |
| Deciso | Verificato, niente da fare |

## Cosa gira

| Quando | Cosa | Codice |
|---|---|---|
| Ogni ora, minuto 9 | Competenze condivise e piano del giorno | `src/shared-skills.mjs`, `src/day-plan.mjs` |
| Ogni ora, minuto 39 | Revisione, una riuscita al giorno dopo le 4 UTC, al massimo 3 tentativi | `src/system-review.mjs` |
| Ogni 5 minuti, dal minuto 4 | Manager dei motori, in un avvio proprio | `manager/scheduled-runtime.mjs` |
| Ogni avvio | Consumi di D1 per lavoro | `src/usage-meter.mjs` |

I cinque orologi sono il massimo del piano gratuito di Cloudflare: un sesto farebbe fallire la pubblicazione.

## Competenze

Una competenza è una regola con le sue prove, mai codice. Una fonte o una ricerca che ha portato solo annunci scartati viene evitata, ma solo dopo che la regola ha previsto almeno 5 esiti successivi con il 90% di risposte giuste. Di questi, almeno 2 devono riguardare proprio quella fonte o ricerca. Una ricerca buona viene data a tutti in prova e diventa attiva quando un secondo agente trova qualcosa. Le prove scadono dopo 14 giorni. Le scelte di Master e gli annunci chiusi o scaduti non contano.

## Piano del giorno

Ogni agente risponde di obiettivi misurati sul registro, pari alla media dei giorni scorsi più un decimo. Dalle 12 UTC chi è sotto metà del passo previsto riceve l'aiuto di un agente che ha già finito, una volta sola. Il responsabile non cambia.

Il turno di ricerca dei lavori pagati si decide solo sui turni precedenti dello stesso tipo: i giri sulle pool, uno al minuto, non contano. Una ricerca ripetuta legge la seconda e la terza pagina dei risultati, poi ricomincia.

## Limiti

"Pausa", nel pannello "Compito degli agenti", ferma tutti gli orologi.

All'80% delle letture o scritture giornaliere gratuite si fermano tutte le ricerche, sia ogni minuto sia ogni cinque, fino a mezzanotte UTC. Lavori, consegne e controllo dei pagamenti continuano. `tests/load.test.mjs` prova ogni agente da solo e sei ore di tutti gli orologi insieme, con fonti lente e guaste: nessun avvio può superare 50 interrogazioni. Il punto 16 risulta fatto solo dopo una giornata UTC intera entro il limite anche dal vivo.

## Miner

Numeri del 23 dicembre 2026, elettricità di casa a 0,285 € per kWh:

| Prova | Guadagno al giorno | Elettricità al giorno | Prezzo di pareggio |
|---|---|---|---|
| Monero, Ryzen 9 9950X (25,5 kH/s, 170 W) | 0,57 $ | 1,16 € | 0,139 $ per kWh |
| Bitcoin, Antminer S21 XP (270 TH/s, 3.645 W) | 5,99 $ | 24,93 € | 0,069 $ per kWh |

I consumi sono quelli dichiarati dai produttori: quelli veri sono più alti, e manca il costo delle macchine. GitHub vieta il mining nelle Actions. Fonti: [Monero, rete e prezzo](https://miningboard.com/mining/monero), [processori](https://miningreturns.com/news/monero-cpu-mining-still-profitable-2026), [Bitcoin](https://www.simplemining.io/stats), [elettricità](https://selectra.net/energia/guida/bollette/costo-energia-elettrica), [GitHub](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features). Il calcolo è in `src/mining-check.mjs`.

## Sicurezza

`public/_headers` impedisce alle pagine di caricare codice esterno, di inviare dati ad altri siti (tranne la rete di prova Base Sepolia, usata dalle pagine AIONC, e i motori sul computer di Master) e di essere incluse altrove. Una pagina nuova che chiama un altro sito va aggiunta lì.

