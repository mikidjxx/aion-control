# VerificaPreMerge3 — verifica tutto prima del merge

Zero spend, niente carta, nessun merge eseguito: questa è la verifica
che precede il merge raggruppato, che resta con approvazione di Mirko.

## Metodo
Audit deterministico (sola stdlib) sulle consegne agente modificate dopo
l'ultimo merge noto PR #486 (2027-01-02 05:59 UTC): completezza
gate+report+script+prima/dopo, compilazione Python, JSON valido, UTF-8,
scan segreti (solo conteggio, mai valori), binari pesanti fuori repo,
regole dure (EverX/MiniMax/Hunyuan ammessi solo citati come evitati/vietati).

## Risultato misurato
- Cartelle verificate: **76**
- Pronte (complete, nessun bloccante): **57**
- Incomplete (escluse dal merge finché non completate): **19**
- Bloccate (errori/segreti/regole): **0**
- File leggeri candidati merge: **416**; binari fuori repo: **761**
- Esito: **PRONTO CON ESCLUSIONI** — deterministico: False (hash piano `7d9dad31136237e8`)

## Escluse incomplete
- aion-cloth-simulation1
- aion-cloth-simulation2
- aion-cloth-simulation3
- aion-emissive-maps1
- aion-emissive-maps2
- aion-fusione-proof-unica
- aion-graficasup3-frames
- aion-operatore-aaa1-jolt-physics
- aion-operatore-aaa10-motore-personalizzato
- aion-operatore-aaa2-terrain3d
- aion-operatore-aaa3-effekseer
- aion-operatore-aaa4-voxel-tools
- aion-operatore-aaa5-recast-navigation
- aion-operatore-aaa6-texture
- aion-operatore-aaa7-animazioni
- aion-operatore-aaa8-modelli-3d
- aion-operatore-aaa9-terreno-procedurale
- aion-procedural-geometry1
- aion-texture-pbr1

## Escluse bloccate
- nessuna

## Gap onesto
Verifica di processo/consegne: non crea sculpt/acting, livello animazione
resta 55,1/100 e monitor film-3D FAIL finché forme/acting < 85. Le cartelle
incomplete possono essere agenti ancora al lavoro al momento dell'audit:
vanno riverificate subito prima del merge, non forzate dentro.
Prossimo: integratore mergia solo le pronte (file leggeri), binari fuori
repo, test Python/JSON/JS/segreti sullo snapshot, verifica main/sito live.
