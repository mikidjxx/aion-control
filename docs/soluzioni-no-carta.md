# Soluzioni gratuite senza carta — batch 2027-01-01 (Oracle escluso)

Mirko ha escluso Oracle (carta di verifica). Batch 3 aggiunte integrate in
`studio/free_ai_router_25d.py` e pannello Pubblica, regola proof ogni 3:

1. **Cloudflare Workers AI** — 10.000 Neurons/giorno gratis su ogni piano,
   reset 00:00 UTC, binding `env.AI` già nel Worker: nessun nuovo account
   o chiave. **Rischio vero**: sul piano Workers Paid l'eccedenza è
   fatturata ($0.011/1.000 Neurons) e il piano AION risulta paid, quindi
   guard rigido in codice: tetto interno 9.000 Neurons stimati/giorno,
   stima pre-chiamata, max_tokens basso, mai modelli paid-only.
   Uso: cervello/storyboard/metadata/QA nel Worker.
2. **Google AI Studio / Gemini free** — chiave gratis senza carta, limiti
   per progetto (non per chiave) da leggere in AI Studio; tetto AION
   prudente 400 req/giorno su Flash-Lite. **Mai collegare billing**: senza
   billing l'eccesso è 429, non una fattura. Avviso dati: nel free tier
   Google può usare prompt/risposte per migliorare i prodotti e revisori
   umani possono leggerli: niente dati sensibili, solo brief cartoon.
   Stato: **collegato e verificato live 2027-01-01** (chiave Mirko via link sicuro): models HTTP 200, chat gemini-3.5-flash-lite HTTP 200, QA multimodale su keyframe benchmark HTTP 200. Nota: gemini-2.5-flash-lite non piu' disponibile per nuovi utenti (404), default aggiornato a gemini-3.5-flash-lite. Nel router: cervello + catena qa-multimodale prima scelta. Pool familiare Gemini: sorella e fratello collegati e verificati live 2027-01-01 (models+chat gemini-3.5-flash-lite HTTP 200), ognuno sul proprio account con consenso, ledger separato e tetto AION 400 req/giorno; routing Mirko, poi sorella, poi fratello, fallback Groq/OpenRouter/interno. Mai billing, niente dati sensibili nel free tier.
3. **Anyscale burst** — provato da Mirko 2027-01-01: l'offerta vista e'
   $500 credit for KubeRay, non GPU hosted utilizzabile; non funziona per
   AION. **Scartato**, niente carta, conta 0.

## Valutati, non nel batch

- **Lightning AI**: Studio CPU free senza carta (restart ~4h, 50 GB);
  crediti GPU starter incerti/rimossi a dic 2026 secondo più fonti:
  conta 0 finché Mirko non verifica in console. Non più "~9h T4" certe.
- **Inferless → Baseten**: team confluito in Baseten (feb 2026); nuovi
  workspace Baseten ricevono crediti importo non pubblicato, senza carta:
  conta 0 finché non verificato.
- **SambaNova free**: 20 req/giorno, 200k token/giorno senza carta:
  nodo riserva piccola già nel router (da-attivare), solo QA difficili.
- **Cerebras**: $5 trial solo con metodo di pagamento verificato: escluso.
- **Mistral API**: free API rimossa nov 2026 (billing richiesto): escluso.
- **Replicate Try for Free**: run limitati senza comprare crediti, modelli
  selezionati: burst manuale occasionale, non pipeline.
- **GitHub Codespaces**: 120 core-hours/mese account personale: dev/QA
  sul repo, non render farm (termini).
- **Datalore**: 120 ore CPU/mese free; **Deepnote**: free 3 editor/5
  progetti macchine piccole. Notebook manuali, non automatizzabili puliti.
- **Paperspace Gradient**: M4000 free legacy, sessioni ≤6h, coda,
  DigitalOcean indirizza i nuovi utenti altrove: manuale, ultima risorsa.
- **StackBlitz/Val.town/Replit**: free deboli/non commerciali per render:
  esclusi.

## Attivazioni Mirko (in ordine)

1. Gemini: FATTO, collegato e verificato live. Mai attivare billing.
2. SambaNova (opzionale): chiave free senza carta via link sicuro.

Fonti verificate 2027-01-01: pricing Cloudflare Workers AI (10.000
Neurons/giorno, $0.011/1.000 oltre su Paid), guide limiti Gemini free
31-12-2026, pricing Anyscale ($100, no card), rate limits SambaNova/
Cerebras, changelog Mistral nov 2026, pricing Lightning/Baseten/
Codespaces/Datalore/Paperspace. Quote free cambiano spesso: riverificare
in console prima di contare ore nel ledger.
