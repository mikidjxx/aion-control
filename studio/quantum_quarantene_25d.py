"""Quantum batch 2 AION senza Quandela (rimosso su richiesta di Mirko).

Restano solo quarantene/esclusioni verificate il 2027-01-02:
1. IQM Resonance Starter: fino a 30 crediti/mese, ma licenza ricerca/
   test/valutazione/feedback: quarantena, mai produzione commerciale.
2. Qollab: guida 100 crediti/30 giorni contraddetta da docs Grant
   Program manuale: manuale, saldo da verificare, grant MIT/open.
3. Alice & Bob Felis: 1h/mese Boson 4 + 1h emulatori ma solo Google
   Cloud Marketplace (carta) e Boson 4 offline manutenzione: escluso.
   Strangeworks Backstage: candidatura, quota non fissa: manuale.

Onesto: QPU non accelera render/video/immagini. Solo QUBO/
ottimizzazione interna contro baseline classica (quantum_25d,
Open Quantum Public, EuroHPC, qBraid/Pasqal simulatori).
"""
from __future__ import annotations
import json

NODI = [
 dict(id="iqm-resonance-starter", stato="manuale", tipo="qpu-quarantena",
      quota="fino a 30 crediti/mese secondo disponibilita', no carta",
      nota="licenza ricerca/test/valutazione/feedback: mai commerciale"),
 dict(id="qollab-ionq", stato="manuale", tipo="qpu-quarantena",
      quota="100 crediti/30 giorni non confermati; Grant Program manuale",
      nota="contraddizione ufficiale: verificare saldo; grant MIT/open 1 anno"),
 dict(id="alice-bob-felis", stato="manuale", tipo="escluso",
      quota="1h Boson4 + 1h emulatori/mese via Google Marketplace",
      nota="carta richiesta e Boson 4 offline: escluso zero-spese"),
 dict(id="strangeworks-backstage", stato="manuale", tipo="candidatura",
      quota="quota non fissa, su candidatura",
      nota="non conteggiato come offerta confermata"),
]

def guard_iqm(scopo: str) -> tuple[bool, str]:
    if scopo.startswith("commerciale"):
        return False, "bloccato: IQM Starter solo ricerca/test/valutazione/feedback"
    return True, "ok solo ricerca/test, crediti secondo disponibilita'"

def guard_qollab(saldo_verificato: float | None,
                 grant_mit_accettato: bool = False) -> tuple[bool, str]:
    if saldo_verificato is None:
        return False, ("bloccato: quota Qollab contraddittoria, "
                       "verificare saldo reale in account")
    if saldo_verificato <= 0:
        return False, "bloccato: saldo Qollab zero, solo Grant Program manuale"
    if not grant_mit_accettato:
        return False, "bloccato: grant richiede pubblicazione MIT/open 1 anno"
    return True, f"ok manuale con saldo verificato {saldo_verificato}"

def guard_alice_bob() -> tuple[bool, str]:
    return False, ("escluso: Google Marketplace richiede carta e "
                   "Boson 4 offline per manutenzione")

def ordine_quantum(scopo: str = "commerciale-interno") -> list[str]:
    """Ordine router: classico sempre primo; quarantene mai automatiche."""
    base = ["classico-annealing", "open-quantum-public", "eurohpc-quantum"]
    if scopo in ("ricerca", "test"):
        base += ["iqm-resonance-starter", "qollab-ionq"]
    return base

def stato() -> dict:
    return dict(nodi=NODI, ordine_commerciale=ordine_quantum(),
                regola="zero spese/carta; IQM/Qollab quarantena; "
                       "Alice&Bob escluso; QPU mai render/video")
if __name__ == "__main__":
    print(json.dumps(stato(), indent=1, ensure_ascii=False))
