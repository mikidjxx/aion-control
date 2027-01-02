# Supporto20-4 — finisher: supportare le attività per finire prima e meglio

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Ruolo
Uno dei 20 agenti di supporto ordinati da Mirko. Angolo specifico: **chiudere**.
Non un'altra proof scollegata: fa finire gli altri agenti prima (meno
contesa/duplicati/scope gonfio) e meglio (Definition of Done, proxy-gate
presto, colli di bottiglia prima del post cosmetico).

Obiettivo tracciato: livello animazione **55,1/100 → 70 cartoon 3D credibile
→ 100 FILM-3D Mecha Cat → 120 assurdo automatizzato**. Assi deboli aiutati
prima: forme 45, ambienti 48, acting 52.

## Meccanismi (modulo originale sola stdlib)
- **Definition of Done prima di partire**: prima/dopo, gate JSON, report con
  gap onesto, script riproducibile, invarianti arena, frozen 0, audio
  −14 LUFS se video, merge raggruppato con ok Mirko.
- **Percorso critico 64 strati** (regola Mirko, pesi somma 64): priorità =
  peso × gap verso 85 × impatto / minuti, bonus ×1,5 ai colli di bottiglia.
- **Scope ladder**: task lunga a basso impatto → scope −30%, mai tagliato il
  "must" qualità (forme/acting sempre scope pieno).
- **Help-pack per asse debole**: helper nominato + consiglio concreto già
  provato in AION (sculpt/strand mai subdivision mergiate=OOM, shapekey +
  margini ≥24px scala 1,615, profondità 1/Z, PBR in scena, IK foot-plant,
  filtri64 LUT, audio −14 LUFS), invarianti arena e soglie Mecha Cat.
- **Proxy-gate al 5% del costo**, retry solo segmento bocciato max 3 poi
  escalation a Mirko; helper soccorre i deboli (−20% tempo modello).
- **Dedup fingerprint** (duplicato = cache), **regole dure fail-closed**
  (carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan UE, Kaggle
  pubblicabile), **onde anti-contesa** max 1 pesante, RAM ≤5.200 MB con
  riserva chat, merge raggruppati ~5 task = 1 approvazione.

## Proof misurata (modello dichiarato VM 4 vCPU / 7,8 GiB)
Backlog 86 task dei campi reali AION (72 valide + 8 duplicati + 5 trappole +
1 debole cronico):
- Pianificate **72 in 28 onde**, duplicati cache **8**, vietate bloccate **5/5**,
  escalation dopo 3 tentativi **1**, help-pack **72/72**
- Tempo modello **2.741,6 → 1.322,2 min (speedup 2,07×)**, baseline
  tutto-insieme con thrash swap, da rimisurare su coda reale
- RAM max onda **5.100 MB** entro budget (naive 129.900 MB richiesti = OOM)
- Approvazioni merge **15 gruppi**, piano deterministico, **gate PASS 10/10**

## Gap onesto
Supporto/processo: ordina, soccorre e fa chiudere gli altri agenti, non crea
sculpt/acting. Livello resta 55,1/100 e monitor film-3D **FAIL** finché
forme/acting <85; speedup da modello, non da agenti veri misurati.
Prossimo: agganciare `pianifica()`/`help_pack()` alla coda dell'agente
indipendente AION Core e sezione `#gestione`, sostituire i minuti modello
con i tempi reali a consegna. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo.
