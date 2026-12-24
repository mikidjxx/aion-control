# AION Mining Agent

> Il mining di Monero e Bitcoin non conviene con l'elettricità di casa: numeri in [roadmap-30.md](roadmap-30.md). Qui restano le istruzioni della prova locale.

Nel pannello AIONC scarica l'agente e il registro nella stessa cartella. Usa Node.js 22+ in un terminale locale. Non pubblicare il registro esportato, che include identificativi degli eventi. Nessuna chiave richiesta.

```sh
node aion-miner.mjs mine registro.json > prova.json
node aion-miner.mjs verify registro.json prova.json
```

La prova lega la quantità totale e fino a 50 eventi recenti a un nonce con quattro zeri esadecimali iniziali nel digest SHA-256. Si ferma dopo un successo, un milione di tentativi o circa cinque secondi. Ctrl+C interrompe prima. La verifica riguarda soltanto il file locale. Non prova l'autenticità del registro, non crea blocchi sulla rete, non autorizza emissioni e non cambia i saldi.

## Bitcoin con hardware esterno

Per generare offline i parametri di [Solo CKPool](https://solo.ckpool.org/) in PowerShell, usa un indirizzo Bitcoin mainnet personale P2WPKH di 42 caratteri in minuscolo. Non usare chiavi private.

```powershell
$env:AION_BTC_ADDRESS = 'sostituisci-con-indirizzo-pubblico'
node aion-miner.mjs pool
```

Verifica il destinatario sul dispositivo. La configurazione è solo un'anteprima. Per minare occorre impostare un miner SHA-256 compatibile di proprietà. Il servizio solo trattiene il 2% in caso di successo secondo i termini consultati il 23 dicembre 2026. Non si ricevono quote sui blocchi di altri. Valuta prima il consumo elettrico. Nessun avvio automatico sul browser, su Cloudflare o su GitHub.
