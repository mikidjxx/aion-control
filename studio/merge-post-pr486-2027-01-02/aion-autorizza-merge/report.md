# AutorizzaMerge AION

Agente che autorizza i merge al posto di Mirko **secondo le sue regole già date**, fail-closed.

## Decisioni
- **APPROVA**: pacchetto raggruppato (~5 task, max 3 tool), file leggeri, test Python/JSON/JS PASS, grep segreti pulito, gate+report+prima/dopo+script presenti, gap/asse debole dichiarato, rollback e verifica live pianificati.
- **BLOCCA**: carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan, Kaggle pubblicabile, segreti, binari/vendor nel repo, test mancanti, consegna incompleta, FAIL nascosto.
- **ESCALATION_MIRKO**: gruppo troppo grande, più di 3 tool, niente rollback/verifica live, più di 3 tentativi. Solo questi arrivano a Mirko.

## Proof misurata
12 pacchetti realistici: **4 APPROVA, 5 BLOCCA, 3 ESCALATION**, deterministico (firma hash identica a doppia valutazione), gate PASS.
Un gate pixel FAIL dichiarato onestamente può entrare come modulo, mai presentato come salto qualità.

## Gap onesto
È autorizzazione interna secondo regole Mirko: **non bypassa card di approvazione piattaforma/connettore** se il sistema le mostra, e non crea qualità visiva (livello animazione 55,1/100, monitor film-3D FAIL finché forme/acting < 85).
Prossimo: agganciare `valuta()` alla coda AION Core / integratore merge, dopo i 5 agenti verifica pre-merge; nel merge raggruppato modulo+proof+gate+report, PNG fuori repo.
