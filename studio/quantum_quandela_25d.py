"""Batch quantum 2 AION: Quandela, quarantene IQM/Qollab, esclusione Alice&Bob.

Verifica 2027-01-02:
1. Quandela Cloud Explorer: 600 s QPU/mese (10 min), no carta,
   uso commerciale interno; no rivendita/servizio a terzi, no training
   AI concorrente senza autorizzazione. Belenos disponibile, Ascella e
   Canopus early 2027 secondo pagina ufficiale; stato hardware da
   ricontrollare prima di ogni job. Token Bearer api.cloud.quandela.com.
2. IQM Resonance Starter: fino a 30 crediti/mese, ma licenza ricerca/
   test/valutazione/feedback: quarantena, mai produzione commerciale.
   Qollab: guida 100 crediti/30 giorni contraddetta da docs Grant
   Program manuale: manuale, saldo da verificare, grant MIT/open.
3. Alice & Bob Felis: 1h/mese Boson 4 + 1h emulatori ma solo Google
   Cloud Marketplace (carta) e Boson 4 offline manutenzione: escluso.
   Strangeworks Backstage: candidatura, quota non fissa: manuale.

Onesto: QPU fotonica non accelera render/video/immagini. Solo QUBO/
ottimizzazione interna contro baseline classica.
"""
from __future__ import annotations
import json

NODI = [
 dict(id="quandela-explorer", stato="da-attivare", tipo="qpu-fotonica",
      quota="600 s QPU/mese + 200 crediti job/shot, no carta",
      nota="commerciale interno; no rivendita/terzi/training AI; "
           "1 job in attesa, max 300 s/job, fair use, no SLA; "
           "hardware da ricontrollare (manutenzione segnalata)"),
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

def costo_crediti_quandela(shots: int) -> float:
    if not 1 <= shots <= 10_000_000:
        raise ValueError("shots fuori range")
    return round(1 + shots * 0.000001, 6)

def guard_quandela(secondi_stimati: float, secondi_residui: float,
                   shots: int, crediti_residui: float,
                   job_in_attesa: int = 0, hardware_disponibile: bool = False,
                   scopo: str = "commerciale-interno") -> tuple[bool, str]:
    if scopo not in ("commerciale-interno", "ricerca", "test"):
        return False, ("bloccato: Quandela vieta rivendita, servizio a terzi "
                       "e training AI concorrente senza autorizzazione")
    if not hardware_disponibile:
        return False, "bloccato: stato QPU non verificato disponibile ora"
    if job_in_attesa >= 1:
        return False, "bloccato: Explorer consente 1 solo job in attesa"
    if secondi_stimati > 300:
        return False, "bloccato: max 300 s per job Explorer"
    if secondi_stimati > secondi_residui:
        return False, (f"bloccato: {secondi_stimati}s > residui "
                       f"{secondi_residui}s/600 mese; mai carta/top-up")
    costo = costo_crediti_quandela(shots)
    if costo > crediti_residui:
        return False, f"bloccato: costo {costo} crediti > residui {crediti_residui}"
    return True, (f"ok Explorer: {secondi_stimati}s, {costo} crediti, "
                  "commerciale interno, zero spese")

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
    base = ["classico-annealing", "quandela-explorer",
            "open-quantum-public", "eurohpc-quantum"]
    if scopo in ("ricerca", "test"):
        base += ["iqm-resonance-starter", "qollab-ionq"]
    return base

def stato() -> dict:
    return dict(nodi=NODI, ordine_commerciale=ordine_quantum(),
                regola="zero spese/carta; Quandela solo interno; "
                       "IQM/Qollab quarantena; Alice&Bob escluso; "
                       "QPU mai render/video")
if __name__ == "__main__":
    print(json.dumps(stato(), indent=1, ensure_ascii=False))
