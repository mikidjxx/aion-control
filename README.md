# AION Control

Pannello di controllo per fare video direttamente, importarli e pubblicarli sui canali, senza spese. Le IA che non fanno video sono spente; Hugging Face e simili partono solo con combo manuali di finalizzazione. Vedi [il pannello](docs/pannello-controllo.md), [descrivi il video](docs/descrivi-video.md) e [lo studio](docs/studio.md).

- Cruscotto: https://aion-control.mikistassi97.workers.dev (serve il token di accesso)
- Come è fatto: [docs/architettura.md](docs/architettura.md)
- Perché è fatto così: [docs/decisioni.md](docs/decisioni.md)
- Look 3D cartoon (pseudo-3D + Blender vero): [docs/3d-cartoon.md](docs/3d-cartoon.md)
- Upload: pagina Import center, con scelta dello scopo (pubblicazione, revisione, archivio, test 2.5D…) e hashtag/caption preimpostati consigliati per TikTok, Instagram Reels e YouTube Shorts

## Pubblicazione

È un Worker Cloudflare con database D1 (`wrangler.jsonc`). Ogni modifica unita a `main` va online da sola. Sulle pull request il controllo `Workers Builds` fallisce sempre, perché le anteprime non sono configurate: contano i test.

## Prove

`node --test` con Node 24. Nessuna prova fa richieste reali o transazioni.

## Regole

- Nessuna spesa, firma o trasferimento senza il sì di Master.
- Nessuna chiave o credenziale nel repository, nei registri o nel database.
- Nessun aggiramento di CAPTCHA, verifiche d'identità o condizioni dei siti, nessuna identità fittizia.
- Un incasso esiste solo con la prova del pagamento. Stime, bozze e AIONC non sono ricavi.


