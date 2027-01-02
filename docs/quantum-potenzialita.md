# Potenzialita' quantum AION — batch 3 (2027-01-02)

Oltre qBraid/Open Quantum/Pasqal/EuroHPC/IQM/Qollab. **Quandela escluso
per scelta di Mirko, mai reintrodurlo.** Nessuna QPU accelera
render/video/immagini: valore solo ottimizzazione combinatoria benchmarkata
contro classico.

## 1. Scheduler H24 esatto quantum-inspired (attivo, locale)
`studio/quantum_potential_25d.py`: selezione job giornalieri sotto quote
condivise (ZeroGPU 300s, CLoD 5 img+1 video, Gemini/Groq/Vaaya, minuti
manuali Mirko, RAM/CPU, Tesser, qBraid, Spark) + conflitti, branch&bound
esatto n<=28. Adapter futuro OR-Tools CP-SAT Apache-2.0 opzionale
(install ~248MB: solo PC/Tesser, non obbligatorio in VM).
Misurato: piano base esatto **990** vs greedy 985, annealing 990,
ZeroGPU usato 291/300s; stress ZeroGPU 200s/manuale 40min esatto **875**
vs greedy 800 (**+75**), annealing 870. Coordinate H24: il piano dice
ogni giorno cosa far partire e cosa rimandare senza sforare quote.

## 2. QAOA statevector locale (attivo, locale)
Simulatore numpy p=1, RAM guard 16*2^n byte, n<=16. Sotto-QUBO 8 job:
probabilita' ottimo **2,11%** vs uniforme 0,39% (5,4x), ma energia attesa
-23,4 vs ottimo classico -38,3: il classico esatto vince, QAOA resta
benchmark per quando Open Quantum/CINECA saranno attivi.
dimod/dwave-samplers Apache-2.0 opzionali per BQM/SA C++.

## 3. Nuovi nodi esterni verificati
- **Quanter Free** (quanter.in): no carta, 300 esperimenti/mese, 40
  CPU-h/mese, simulatore 26 qubit, API piccoli circuiti senza key,
  QAOA/QSVM/VQE. Termini commerciali **non trovati** e QPU reali non
  ancora disponibili: quarantena, solo test manuali sintetici, mai
  automatico/commerciale finche' termini non verificati.
- **CINECA SOL / TGCC RUBY** (doc Pasqal HPC): SOL a Bologna via
  Leonardo/Slurm, chi/costo/come "coming soon"; TGCC Francia free per
  open research R&D europea via eDARI/EuroHPC. Pacchetto candidatura
  `pacchetto_cineca()` pronto, manuale.
- **Azure Quantum escluso**: crediti solo candidatura, workspace
  pay-as-you-go e storage a consumo: fuori zero-spese/carta.

Fonti: https://quanter.in · https://docs.pasqal.com/hpc-access/access-qpus/
· https://docs.pasqal.com/hpc-access/cineca/apply/
