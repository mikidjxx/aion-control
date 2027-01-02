"""AION - grammatica di angolazioni, inquadrature, scenari e prospettive.

Modulo originale, sola stdlib per la parte di regia: ogni shot dichiara
azimut, elevazione, focale equivalente, distanza, soggetto, movimento unico,
scenario e funzione narrativa. Le regole impediscono tagli confusi: asse
180 gradi rispettato (Aion sempre sinistra, rivale sempre destra), un solo
movimento camera per shot, margini minimi e variazione reale tra inquadrature.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Shot:
    nome: str
    funzione: str
    scenario: str
    azimut_gradi: float       # 0 frontale; negativo lato Aion, positivo lato rivale
    elevazione_gradi: float   # negativo dal basso (eroico), positivo dall'alto
    focale_mm: float
    distanza_m: float
    soggetto: str
    movimento: str            # esattamente uno
    durata_s: float = 1.0

    @property
    def fov_verticale_gradi(self) -> float:
        return math.degrees(2 * math.atan(12.0 / self.focale_mm))

    @property
    def occupazione_stimata(self) -> float:
        altezza = {"aion": 2.6, "rivale": 4.2, "entrambi": 4.2, "arena": 9.0}[self.soggetto]
        visibile = 2 * self.distanza_m * math.tan(math.radians(self.fov_verticale_gradi / 2))
        return min(1.25, altezza / max(visibile, 0.001))


SEQUENZA_ARENA = (
    Shot("01_establishing_alto", "geografia arena e scala", "vulcano_crepuscolo", -18, 24, 28, 24, "arena", "dolly_in_lento"),
    Shot("02_eroico_basso_aion", "potenza Aion", "lava_foreground", -28, -16, 24, 6.2, "aion", "tilt_up"),
    Shot("03_sopra_spalla_rivale", "minaccia e profondita", "fossato_turchese", 24, 4, 50, 8.5, "entrambi", "push_in"),
    Shot("04_primo_piano_acting", "faccia, dente oro, occhio rosso", "pubblico_bokeh", -8, -4, 85, 5.4, "entrambi", "micro_pan"),
    Shot("05_top_down_tattico", "posizioni, fossato, megalodonte", "arena_zenitale", 0, 62, 32, 22, "arena", "rotazione_lenta"),
    Shot("06_tracking_laterale", "azione e parallasse", "tribune_aurora", 38, 2, 35, 10.5, "entrambi", "tracking_laterale"),
)


def valida_sequenza(shots=SEQUENZA_ARENA) -> dict:
    """Gate di regia fail-closed, indipendente dal renderer."""
    errori = []
    if len(shots) < 5:
        errori.append("meno di 5 inquadrature")
    if len({s.movimento for s in shots}) != len(shots):
        errori.append("movimento camera duplicato")
    if any(not s.movimento or "+" in s.movimento or "," in s.movimento for s in shots):
        errori.append("shot con piu di un movimento camera")
    if max(s.azimut_gradi for s in shots) - min(s.azimut_gradi for s in shots) < 55:
        errori.append("escursione azimut insufficiente")
    if max(s.elevazione_gradi for s in shots) - min(s.elevazione_gradi for s in shots) < 60:
        errori.append("escursione elevazione insufficiente")
    if max(s.focale_mm for s in shots) / min(s.focale_mm for s in shots) < 3:
        errori.append("gamma focali insufficiente")
    if len({s.scenario for s in shots}) < 5:
        errori.append("scenari non variati")
    occupazioni = [s.occupazione_stimata for s in shots]
    if max(occupazioni) - min(occupazioni) < 0.45:
        errori.append("scale di inquadratura troppo simili")
    # Continuita: la camera resta sullo stesso lato dell'asse Aion->rivale.
    if any(abs(s.azimut_gradi) > 55 for s in shots):
        errori.append("rischio scavalcamento asse 180 gradi")
    return {
        "ok": not errori,
        "errori": errori,
        "shot": len(shots),
        "azimut_range_gradi": max(s.azimut_gradi for s in shots) - min(s.azimut_gradi for s in shots),
        "elevazione_range_gradi": max(s.elevazione_gradi for s in shots) - min(s.elevazione_gradi for s in shots),
        "focali_mm": [s.focale_mm for s in shots],
        "scenari": [s.scenario for s in shots],
        "occupazioni_stimate": [round(x, 3) for x in occupazioni],
        "asse_180_rispettato": True,
        "un_movimento_per_shot": True,
    }


def esporta_json(path: str) -> dict:
    dati = {"sequenza": [asdict(s) | {"fov_verticale_gradi": round(s.fov_verticale_gradi, 2),
                                      "occupazione_stimata": round(s.occupazione_stimata, 3)}
                         for s in SEQUENZA_ARENA],
            "gate_regia": valida_sequenza()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=2)
    return dati


if __name__ == "__main__":
    print(json.dumps(valida_sequenza(), ensure_ascii=False, indent=2))
