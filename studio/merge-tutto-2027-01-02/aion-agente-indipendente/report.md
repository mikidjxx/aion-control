# Agente indipendente dentro AION — AION Core Agent

Mirko ha chiarito: non un agente "mio" (di Muse/chat), ma un agente
**indipendente di AION**, dentro AION, che gestisce AION.

## Cos'è
Modulo autonomo del motore, zero dipendenze (solo stdlib Python):
`agente_indipendente.py`. Ha identità propria (`aion-core-*`), memoria
propria persistente (stato JSON con scrittura atomica) e registro
decisioni append-only con catena hash verificabile. Se la chat si
blocca o si chiude, lui riparte dal suo stato: stessa identità,
stessa coda, stesso registro.

## Cosa gestisce da solo
- **Coda task per campo** (grafica3d, vfx, rendering, applicazioni3d,
  dettagli, gpu_alt, librerie, tool, sito, audio, acting, camera) con
  priorità, dipendenze e concorrenza per campo (rendering/grafica3d
  serializzati a 1 sulla VM 4 vCPU).
- **Gate qualità benchmark**: saturazione ≥0,30, dettaglio ≥0,025,
  contrasto ≥0,14 + checklist semantica forme/materiali/acting/camera/
  audio. FAIL = task bocciata con asse debole nominato, riprova fino a
  3 tentativi, poi escalation a Mirko. Mai FAIL presentato come salto.
- **Regole dure in codice**: niente carta, niente spesa, niente
  YouTube diretto, EverX evitato, pubblicazione solo manuale. Una task
  che le viola nasce "vietata", non parte.
- **Anti-duplicato**: stessa task attiva già in coda = bloccata.
- **Quota fail-closed**: piano hero 231/300 (LTX 156 + Wan 75), quota
  scalata solo a gate PASS, extra oltre quota bloccato con motivo.
- **Merge raggruppati**: pacchetto pronto ogni 3 tool o circa 5 task,
  sempre con `richiede_approvazione_mirko: true` — prepara, non mergia
  da solo.
- **Guardia risorse**: carico CPU e disco libero controllati a ogni
  tick; lavoro pesante aspetta se la macchina è satura (nella prima
  proof ha bloccato davvero gli hero con la VM contesa).
- **Auto-audit**: task per stato, campi senza lavoro, task stantie,
  quota rimasta, integrità registro.

## Proof eseguita (gate PASS)
18 task simulate dei campi reali + trappole: 13 fatte, 1 duplicato
bloccato, 3 vietate (carta/YouTube diretto/EverX), dipendenza shell
fur rispettata, VFX con dettaglio 0,018 bocciato con asse nominato e
riprovato, quota 231/300 con 69 di riserva e hero extra da 100
bloccato, 3 pacchetti merge pronti (tool x3, task x5, task x5),
riavvio senza chat con stessa identità e registro integro.

## Gap onesto
È un cervello regole+gate deterministico, non un LLM: decide *cosa
parte, cosa è bocciato, cosa è vietato, quando raggruppare*, ma non
genera contenuti. Il passo successivo è agganciarlo nel merge
raggruppato (approvazione Mirko) al motore/sito: sezione `#agente`
che mostra coda/gate/quota/pacchetti, e i runner che leggono `tick()`
invece di partire a mano. Opzionale dopo: cervello LLM gratuito
(Groq/OpenRouter già collegati) solo per proporre nuove task, con
questo gate che resta l'autorità finale.

Zero spend, niente carta, nessun merge eseguito.
