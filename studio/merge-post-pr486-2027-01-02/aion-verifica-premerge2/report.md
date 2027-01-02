# VerificaPreMerge2 - verifica tutto prima del merge

Snapshot UTC: 2027-01-02T06:23:58.041240+00:00
Cutoff ultimo merge: PR #486 2027-01-02T05:59:14Z

## Esito
- Candidate dopo PR #486: **66**
- Pronte al merge raggruppato: **52**
- Bloccate fail-closed: **14**
- Complete 4/4 tra candidate: **52**
- Gate JSON validi/rotti: **60/0**
- Python compila/rotti: **122/0**; JS ok/rotti: **0/0**
- Possibili segreti: **0**
- File pesanti >5MB da escludere dal repo: **1**
- Gruppi script duplicati: **0**
- Verdetto verificatore: **PASS**

## Pronte
- `aion-autorizza-merge`
- `aion-emissive-maps3`
- `aion-fisica-movimenti1`
- `aion-fisica-movimenti2`
- `aion-fisica-movimenti3`
- `aion-inverse-kinematics1`
- `aion-inverse-kinematics2`
- `aion-inverse-kinematics3`
- `aion-luci-volumetriche1`
- `aion-luci-volumetriche2`
- `aion-luci-volumetriche3`
- `aion-materiali-pbr1`
- `aion-materiali-pbr2`
- `aion-materiali-pbr3`
- `aion-particelle1`
- `aion-particelle2`
- `aion-post-processing1`
- `aion-post-processing2`
- `aion-post-processing3`
- `aion-procedural-geometry2`
- `aion-procedural-geometry3`
- `aion-shader-ambienti1`
- `aion-shader-ambienti2`
- `aion-shader-ambienti3`
- `aion-ssr-reflection1`
- `aion-ssr-reflection2`
- `aion-ssr-reflection3`
- `aion-supporto20-1`
- `aion-supporto20-10`
- `aion-supporto20-11`
- `aion-supporto20-12`
- `aion-supporto20-13`
- `aion-supporto20-14`
- `aion-supporto20-16`
- `aion-supporto20-17`
- `aion-supporto20-18`
- `aion-supporto20-19`
- `aion-supporto20-2`
- `aion-supporto20-20`
- `aion-supporto20-3`
- `aion-supporto20-5`
- `aion-supporto20-6`
- `aion-supporto20-7`
- `aion-supporto20-8`
- `aion-supporto20-9`
- `aion-texture-pbr2`
- `aion-texture-pbr3`
- `aion-verifica-premerge1`
- `aion-verifica-premerge5`
- `aion-volumetric-fog1`
- `aion-volumetric-fog2`
- `aion-volumetric-fog3`

## Bloccate con motivo
- `aion-cloth-simulation1`: manca gate; manca report; manca prima_dopo
- `aion-cloth-simulation2`: manca report
- `aion-cloth-simulation3`: manca report
- `aion-emissive-maps1`: manca report
- `aion-emissive-maps2`: manca gate; manca report; manca prima_dopo
- `aion-fusione-proof-unica`: manca report
- `aion-graficasup3-frames`: manca gate; manca report; manca script; manca prima_dopo
- `aion-particelle3`: manca report
- `aion-procedural-geometry1`: manca gate; manca report
- `aion-supporto20-15`: manca report
- `aion-supporto20-4`: manca report
- `aion-texture-pbr1`: manca report
- `aion-verifica-premerge3`: manca gate; manca report; manca prima_dopo
- `aion-verifica-premerge4`: manca gate; manca report; manca script; manca prima_dopo

## Regole dure
- niente carta/spesa
- YouTube diretto in pausa
- EverX evitato
- MiniMax/Hunyuan UE vietati
- Kaggle mai pubblicabile
- merge solo con approvazione Mirko o suo delegato esplicito

Gap onesto: verifica di processo/integrita, non qualita visiva. Livello animazione 55,1/100, monitor film-3D FAIL finche forme/acting <85. Snapshot su cartelle ancora in scrittura da altri agenti: riverificare subito prima del merge vero. Nel merge raggruppato con approvazione Mirko: modulo + gate + report + audit, PNG fuori repo.
