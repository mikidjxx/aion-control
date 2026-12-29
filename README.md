# AION Control

Studio di otto ruoli e motori IA gratuiti per storie originali in stile anime. Obiettivo: un episodio verticale di oltre un minuto ogni tre giorni, senza spese. Le ricerche di lavori pagati e pool crypto restano archiviate e spente. Vedi [lo studio](docs/studio.md).

- Cruscotto: https://aion-control.mikistassi97.workers.dev (serve il token di accesso)
- Come è fatto: [docs/architettura.md](docs/architettura.md)
- Perché è fatto così: [docs/decisioni.md](docs/decisioni.md)
- Stato delle 30 priorità: pagina "Roadmap" del cruscotto, regole in [docs/roadmap-30.md](docs/roadmap-30.md)

## Pubblicazione

È un Worker Cloudflare con database D1 (`wrangler.jsonc`). Ogni modifica unita a `main` va online da sola. Sulle pull request il controllo `Workers Builds` fallisce sempre, perché le anteprime non sono configurate: contano i test.

## Prove

`node --test` con Node 24. Nessuna prova fa richieste reali o transazioni.

## Regole

- Nessuna spesa, firma o trasferimento senza il sì di Master.
- Nessuna chiave o credenziale nel repository, nei registri o nel database.
- Nessun aggiramento di CAPTCHA, verifiche d'identità o condizioni dei siti, nessuna identità fittizia.
- Un incasso esiste solo con la prova del pagamento. Stime, bozze e AIONC non sono ricavi.


