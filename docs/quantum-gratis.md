# Quantum gratis AION — batch 3

Onesto: **QPU non accelera render, video o immagini**. Uso possibile:
ottimizzazione combinatoria QUBO (palette/layout/quote/scheduling),
sempre contro simulated annealing classico interno.

## 1. Open Quantum Public — da attivare
- $50 Spark ogni 90 giorni, no carta, scadenza 90 giorni dal claim.
- QPU IonQ/Rigetti/IQM/AQT; Public circa metà prezzo.
- Circuiti/risultati pubblici/non confidenziali: solo sintetico non
  sensibile, conferma esplicita, costo stimato, mai top-up.
- Attivazione: account su https://www.openquantum.com/pricing →
  SDK Keys → Create SDK Key. Client ID pubblico `s_...`, Client Secret
  segreto: multi-secret, non incollarlo in chat; serve vault dedicato.
- Fonti: https://www.openquantum.com/pricing ·
  https://docs.openquantum.com/concepts/credits/ ·
  https://docs.openquantum.com/core-sdk/authentication/

## 2. Simulatori qBraid attivo-verificato / Pasqal da attivare
- qBraid Free verificato live 2027-01-02: crediti qBraid/AWS 0,
  autoRecharge non abilitato, autoSwitchToCredits OFF, quota QIR
  100/giorno e GPU-sim 25/giorno. Tiny job Bell QASM3 100 shot su
  QIR Simulator completato, conteggi 00=44 e 11=56, costo 0 crediti.
  Guard: solo simulatore free con pricing/estimate 0; QPU e paid bloccati.
  Account/API key: https://account.qbraid.com · header X-API-Key.
- Pasqal Explorer: EMU_FREE CPU free, max 10 concorrenti, bassa
  priorità. Login/service account + project ID; FRESNEL fuori.
  https://docs.pasqal.com/cloud/set-up/
- Open Quantum è collegabile in qBraid Lab; job fatturati account
  Open Quantum, crediti Spark.

## 3. EuroHPC — candidatura manuale
- Quantum Access Pilot: academia/industria/pubblico UE, gratis se
  approvato, cut-off mensili, progetti 3/6 mesi.
- Pacchetto AION generato da `studio/quantum_25d.py:pacchetto_eurohpc`.
- Portale: https://access.eurohpc-ju.europa.eu/calls/59
- Verificare in portale status industria/SME, sistemi, ore QPU e cut-off.

## Alternative escluse/manuali
- IBM Open: 10 min/28 giorni, promo 180 min/12 mesi se idoneo; carta
  verifica possibile e posizionamento learning: stop se chiede carta.
- D-Wave Leap trial: demo, nessun token API arbitrario; LaunchPad
  3 mesi solo candidatura qualificata.
- Quantum Inspire: termini non commerciali, escluso pubblicazione.
