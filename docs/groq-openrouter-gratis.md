# Groq + OpenRouter gratis nel cervello AION

Verificato 2027-01-01. Correzione onesta: nessuno dei due è "full gratis illimitato".

## Groq Free
- **Collegato e verificato live 2027-01-01**: chiave nel vault sicuro Muse (`custom.groq`), mai in chat/repo/log. Test reali HTTP 200 su `/models` e chat `qwen/qwen3.8-27b`, con header quota rimasta.
- Account free, carta non richiesta per il free plan.
- Chat principali (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`): 10 richieste/min, 100/giorno, 8.000 token/min, 200.000/giorno.
- Whisper: 10/min, 100/giorno, 1.800 audio-sec/ora, 7.200/giorno. TTS Orpheus: 10/min, 100/giorno.
- Limiti per organizzazione, possono cambiare: la pagina Limits in console fa fede.
- AION cap prudente: 90/giorno. Usi: storyboard, metadata, caption, QA, prompt, trascrizione, TTS.
- Nota modelli reasoning: possono spendere tutto il cap token in reasoning e restituire testo vuoto; per testi brevi preferire `qwen/qwen3.8-27b` o alzare max_tokens.

## OpenRouter free
- Account free, carta non richiesta. Solo modelli `:free` / `openrouter/free` a $0.
- 20 richieste/min, 50/giorno senza crediti comprati. 1.000/giorno solo dopo $10 crediti comprati una volta: AION non lo usa (zero spese).
- Saldo negativo blocca anche i free; fallback a modelli pagati vietato.
- AION cap prudente: 47/giorno, guardia `max_price=0`, `allow_fallbacks=false`.
- Usi: riserva storyboard/metadata/caption/QA/prompt.
- Stato: chiave Mirko collegata nel vault sicuro e verificata live 2027-01-01 (free tier, uso $0; test chat `openrouter/free` → modello `:free`, costo $0, `max_price=0`, `allow_fallbacks=false`; modelli pagati rifiutati dall'helper). Mai chiave in chat/repo, non comprare crediti.

## Routing
`studio/brain_router_25d.py`: compito → Groq (collegato) / OpenRouter → fallback interno deterministico sempre disponibile. Quote nel ledger, stato nel pannello Pubblica. Dati privati mai inviati: solo prompt/caption AION.

Fonti: https://console.groq.com/docs/rate-limits · https://console.groq.com/docs/models · https://openrouter.ai/docs/api-reference/limits · https://openrouter.ai/blog/how-to-get-the-lowest-cost-llm-inference-on-openrouter/
