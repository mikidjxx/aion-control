"""AION FisicaMovimenti1 - motore fisica movimenti originale dentro AION.

Meccanismi generici ispirati a software liberi di fisica (nessun codice copiato):
- Pymunk/Chipmunk2D (MIT), Box2D (MIT), Matter.js (MIT): corpi rigidi 2D,
  contatti, attrito, restituzione.
- Bullet (zlib) / Jolt (MIT) / Rapier (Apache-2.0): substep, solver iterativo,
  vincoli, ragdoll.
- MuJoCo (Apache-2.0): molle-smorzatori per follow-through e recoil.

Implementazione originale sola stdlib+numpy: XPBD/Verlet per catene
(criniera, cravatta, pelo), corpi circolari con rotazione per detriti,
molla smorzata per recoil, proiettile con squash-and-stretch a volume
conservato, foot-plant senza penetrazione del suolo.
Zero GPU, zero spend, nessuna carta.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class CorpoCircolare:
    """Corpo rigido 2D semplificato: detriti, rocce, proiettili scenici."""

    pos: np.ndarray
    vel: np.ndarray
    raggio: float
    massa: float = 1.0
    angolo: float = 0.0
    vel_angolare: float = 0.0
    restituzione: float = 0.45
    attrito: float = 0.72
    attivo: bool = True
    rimbalzi: int = 0

    def energia(self, gravita: float, suolo_y: float) -> float:
        cinetica = 0.5 * self.massa * float(np.dot(self.vel, self.vel))
        potenziale = self.massa * gravita * max(0.0, suolo_y - float(self.pos[1]))
        rotazionale = 0.5 * self.massa * self.raggio**2 * self.vel_angolare**2
        return cinetica + potenziale + rotazionale


@dataclass
class CatenaVerlet:
    """Catena XPBD/Verlet: criniera, cravatta, ciocche, coda, cloth-lite."""

    punti: np.ndarray  # (n,2)
    prev: np.ndarray
    lunghezze: np.ndarray  # (n-1,)
    pin: np.ndarray  # ancora (testa/collo)
    gravita: float = 900.0
    smorzamento: float = 0.985
    iterazioni: int = 14
    residuo_max: float = 0.0

    @classmethod
    def da_ancora(cls, ancora, n: int, passo: float, direzione=(0.25, 1.0)):
        d = np.array(direzione, dtype=float)
        d = d / max(1e-9, np.linalg.norm(d))
        punti = np.array([np.array(ancora, dtype=float) + d * passo * i for i in range(n)])
        return cls(
            punti=punti.copy(),
            prev=punti.copy(),
            lunghezze=np.full(n - 1, passo, dtype=float),
            pin=np.array(ancora, dtype=float),
        )

    def step(self, dt: float, ancora, vento=(0.0, 0.0), suolo_y: float | None = None):
        self.pin = np.array(ancora, dtype=float)
        vel = (self.punti - self.prev) * self.smorzamento
        self.prev = self.punti.copy()
        accel = np.array([vento[0], self.gravita + vento[1]], dtype=float)
        self.punti = self.punti + vel + accel * dt * dt
        self.punti[0] = self.pin
        for _ in range(self.iterazioni):
            self.punti[0] = self.pin
            for i in range(len(self.lunghezze)):
                delta = self.punti[i + 1] - self.punti[i]
                dist = max(1e-9, float(np.linalg.norm(delta)))
                diff = (dist - self.lunghezze[i]) / dist
                if i == 0:
                    self.punti[i + 1] -= delta * diff
                else:
                    self.punti[i] += delta * 0.5 * diff
                    self.punti[i + 1] -= delta * 0.5 * diff
            if suolo_y is not None:
                self.punti[:, 1] = np.minimum(self.punti[:, 1], suolo_y)
        distanze = np.linalg.norm(np.diff(self.punti, axis=0), axis=1)
        self.residuo_max = float(np.max(np.abs(distanze - self.lunghezze))) if len(distanze) else 0.0
        return self.punti


@dataclass
class MollaSmorzata:
    """Recoil / follow-through: x'' = -k(x-target) - c x' (semi-implicito)."""

    x: float = 0.0
    v: float = 0.0
    k: float = 90.0
    c: float = 9.0
    target: float = 0.0

    def impulso(self, dv: float):
        self.v += dv

    def step(self, dt: float) -> float:
        # substep per stabilita' con k alti
        n = max(1, int(math.ceil(dt / (1.0 / 240.0))))
        h = dt / n
        for _ in range(n):
            a = -self.k * (self.x - self.target) - self.c * self.v
            self.v += a * h
            self.x += self.v * h
        return self.x


@dataclass
class MondoFisica:
    suolo_y: float
    gravita: float = 1500.0  # px/s^2 in spazio scena proof
    corpi: list = field(default_factory=list)
    catene: list = field(default_factory=list)
    penetrazione_max: float = 0.0
    substep: int = 4

    def aggiungi(self, corpo: CorpoCircolare):
        self.corpi.append(corpo)
        return corpo

    def step(self, dt: float):
        h = dt / self.substep
        for _ in range(self.substep):
            for corpo in self.corpi:
                if not corpo.attivo:
                    continue
                corpo.vel[1] += self.gravita * h
                corpo.pos = corpo.pos + corpo.vel * h
                corpo.angolo += corpo.vel_angolare * h
                # contatto suolo: clamp + restituzione + attrito + rotolamento
                limite = self.suolo_y - corpo.raggio
                if corpo.pos[1] > limite:
                    self.penetrazione_max = max(
                        self.penetrazione_max, float(corpo.pos[1] - limite)
                    )
                    corpo.pos[1] = limite
                    if corpo.vel[1] > 0:
                        if corpo.vel[1] > 60.0:
                            corpo.rimbalzi += 1
                        corpo.vel[1] = -corpo.vel[1] * corpo.restituzione
                        if abs(corpo.vel[1]) < 28.0:
                            corpo.vel[1] = 0.0
                    corpo.vel[0] *= corpo.attrito
                    # rotolamento coerente col moto orizzontale
                    corpo.vel_angolare = corpo.vel[0] / max(1.0, corpo.raggio)
                    if abs(corpo.vel[0]) < 2.0:
                        corpo.vel[0] = 0.0
                        corpo.vel_angolare = 0.0
            self._collisioni_cerchi()
            # le collisioni possono spingere un corpo sotto il suolo:
            # secondo clamp nello stesso substep (penetrazione post-step = 0)
            for corpo in self.corpi:
                limite = self.suolo_y - corpo.raggio
                if corpo.pos[1] > limite:
                    corpo.pos[1] = limite
                    if corpo.vel[1] > 0:
                        corpo.vel[1] = 0.0

    def _collisioni_cerchi(self):
        for i in range(len(self.corpi)):
            for j in range(i + 1, len(self.corpi)):
                a, b = self.corpi[i], self.corpi[j]
                delta = b.pos - a.pos
                dist = float(np.linalg.norm(delta))
                min_dist = a.raggio + b.raggio
                if dist <= 1e-9 or dist >= min_dist:
                    continue
                n = delta / dist
                overlap = min_dist - dist
                totale = a.massa + b.massa
                a.pos -= n * overlap * (b.massa / totale)
                b.pos += n * overlap * (a.massa / totale)
                vel_rel = float(np.dot(b.vel - a.vel, n))
                if vel_rel < 0:
                    e = min(a.restituzione, b.restituzione)
                    impulso = -(1.0 + e) * vel_rel / (1.0 / a.massa + 1.0 / b.massa)
                    a.vel -= n * impulso / a.massa
                    b.vel += n * impulso / b.massa


def salto_parabolico(t: float, t0: float, t1: float, altezza: float) -> float:
    """Quota (px sopra suolo) di un salto con gravita': parabola vera."""
    if t <= t0 or t >= t1:
        return 0.0
    u = (t - t0) / (t1 - t0)
    return 4.0 * altezza * u * (1.0 - u)


def squash_stretch(quota: float, altezza_max: float, contatto: float) -> tuple[float, float]:
    """Scala (sx, sy) a volume ~conservato: stretch in volo, squash a contatto."""
    if contatto > 0:
        sy = 1.0 - 0.22 * contatto
    else:
        sy = 1.0 + 0.13 * min(1.0, quota / max(1.0, altezza_max))
    sx = 1.0 / math.sqrt(max(0.4, sy))
    return sx, sy


def jerk_totale(posizioni: np.ndarray, dt: float) -> float:
    """Somma |jerk| medio: misura di fluidita' del moto (piu' basso = meglio)."""
    if len(posizioni) < 4:
        return 0.0
    vel = np.diff(posizioni, axis=0) / dt
    acc = np.diff(vel, axis=0) / dt
    jerk = np.diff(acc, axis=0) / dt
    return float(np.mean(np.linalg.norm(jerk, axis=1)))


REGISTRO_SOFTWARE = [
    {"nome": "Pymunk / Chipmunk2D", "licenza": "MIT", "ruolo": "corpi rigidi 2D, contatti, attrito/restituzione", "uso_aion": "meccanismi replicati originalmente, nessun codice copiato"},
    {"nome": "Box2D", "licenza": "MIT", "ruolo": "solver vincoli, ragdoll, CCD", "uso_aion": "meccanismi replicati originalmente"},
    {"nome": "Matter.js", "licenza": "MIT", "ruolo": "fisica 2D web (gia' in AION via software-online)", "uso_aion": "registro, integrazione browser esistente"},
    {"nome": "Bullet / pybullet", "licenza": "zlib", "ruolo": "rigid body 3D, ragdoll, vincoli", "uso_aion": "candidato processo esterno, meccanismi replicati"},
    {"nome": "Jolt Physics", "licenza": "MIT", "ruolo": "fisica 3D videogiochi moderni, character controller", "uso_aion": "candidato esterno Godot/PC, meccanismi replicati"},
    {"nome": "Rapier", "licenza": "Apache-2.0", "ruolo": "fisica 2D/3D Rust+WASM deterministica", "uso_aion": "candidato runner WebGPU/WASM PC Mirko"},
    {"nome": "MuJoCo", "licenza": "Apache-2.0", "ruolo": "dinamica articolata, molle, contatti morbidi", "uso_aion": "meccanismi molla-smorzatore replicati"},
    {"nome": "XPBD (metodo)", "licenza": "pubblicazione/metodo", "ruolo": "catene/cloth/soft-body stabili a iterazioni", "uso_aion": "implementazione originale criniera/cravatta"},
]
