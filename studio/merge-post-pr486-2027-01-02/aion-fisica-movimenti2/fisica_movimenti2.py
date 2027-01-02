"""FisicaMovimenti2 — fisica dei movimenti dentro AION.

Integra Pymunk 7.1.0 (MIT, motore Chipmunk2D) come software libero reale,
con un adattatore cartoon AION originale sopra:
- corpi rigidi con massa/inerzia, gravita', attrito, restituzione, collisioni
- impulsi regia: affondo/morso Aion, shockwave ruggito, recoil rivale,
  chest-beat, detriti arena che rimbalzano e si assestano
- molle di ritorno "home" (recitazione: stagger e settle, niente scivolamenti)
- catena secondaria criniera/coda con PinJoint (secondary motion vero)
- layer cartoon: squash-stretch da velocita'/impatto, anticipazione,
  slow-motion all'impatto, gravita' scalata per beat
- timestep fisso 1/240 deterministico, validazione contro teoria
  (rimbalzo, proiettile, pendolo) prima di fidarsi della proof

Invarianti AION: Aion sinistra 2,6 m, 1 dente oro, cravatta oro;
rivale destra 4,2 m (scala 1,615), solo occhio destro anatomico rosso,
sinistro cicatrice; esattamente 1 megalodonte; niente testo in scena.
Zero spend, niente carta, nessun asset esterno.
"""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import pymunk

G = -9.81
DT = 1.0 / 240.0


def _body(space, mass, pos, radius, friction=0.9, elasticity=0.1, moment=None):
    moment = moment if moment is not None else pymunk.moment_for_circle(mass, 0, radius)
    b = pymunk.Body(mass, moment)
    b.position = pos
    s = pymunk.Circle(b, radius)
    s.friction = friction
    s.elasticity = elasticity
    space.add(b, s)
    return b, s


class FisicaAION:
    """Scena arena 1v1 guidata da fisica vera, regia a beat."""

    def __init__(self):
        self.space = pymunk.Space()
        self.space.gravity = (0, G)
        self.space.damping = 0.92
        # piattaforma arena + pareti fossato
        static = self.space.static_body
        ground = pymunk.Segment(static, (-30, -0.05), (30, -0.05), 0.05)
        ground.friction = 1.0
        ground.elasticity = 0.05
        self.space.add(ground)
        for wx in (-4.3, 4.3):  # pareti arena: detriti restano in scena
            wall = pymunk.Segment(static, (wx, 0), (wx, 8), 0.05)
            wall.friction = 0.4; wall.elasticity = 0.35
            self.space.add(wall)
        # personaggi: massa diversa = peso diverso (rivale 3,25x Aion)
        self.aion, _ = _body(self.space, 80, (-1.75, 1.35), 0.55, friction=1.2, moment=float("inf"))  # root sempre dritto
        self.rival, _ = _body(self.space, 260, (1.55, 2.15), 0.95, friction=1.2, moment=float("inf"))
        self.aion_home = (-1.75, 1.35)
        self.rival_home = (1.55, 2.15)
        # molle home: stagger/settle recitati, non pattinaggio
        for body, home, k, d in ((self.aion, self.aion_home, 3800, 900),
                                 (self.rival, self.rival_home, 11000, 1500)):
            anchor = pymunk.Body(body_type=pymunk.Body.STATIC)
            anchor.position = home
            self.space.add(anchor, pymunk.DampedSpring(body, anchor, (0, 0), (0, 0), 0.0, k, d))
        # catena criniera: 6 segmenti PinJoint, secondary motion
        self.mane = []
        prev, prev_pos = self.aion, (-0.35, 1.15)
        for i in range(6):
            seg, shape = _body(self.space, 0.35, (-2.1 - 0.16 * i, 2.45 - 0.13 * i), 0.09,
                               friction=0.2, elasticity=0.0)
            shape.filter = pymunk.ShapeFilter(group=7)  # niente auto-collisioni
            joint = pymunk.PinJoint(prev, seg, prev_pos, (0.08, 0.05))
            joint.collide_bodies = False
            self.space.add(joint)
            self.mane.append(seg)
            prev, prev_pos = seg, (-0.08, -0.05)
        # detriti arena: rocce che cadono/rimbalzano/rotolano
        self.rocks = []
        for i, (x, y, r) in enumerate([(-0.35, 4.6, 0.16), (0.15, 5.4, 0.22), (0.7, 4.9, 0.13),
                                       (-3.2, 5.8, 0.12), (3.0, 5.2, 0.18), (3.55, 4.7, 0.14)]):
            rock, _ = _body(self.space, 6 + 30 * r, (x, y), r, friction=0.8, elasticity=0.35)
            rock.velocity = (0.4 * ((i % 3) - 1), 0)
            self.rocks.append((rock, r))
        self.contacts = 0
        self.max_penetration = 0.0
        self.events = []
        self._fired = set()

    def _impulse(self, name, t, fn):
        if name not in self._fired:
            self._fired.add(name)
            fn()
            self.events.append({"beat": name, "t": round(t, 3)})

    def step(self, t):
        # beat regia -> impulsi fisici (una sola azione leggibile per beat)
        if t >= 0.55:
            self._impulse("affondo_morso", t, lambda: self.aion.apply_impulse_at_local_point((430, 110)))
        if t >= 0.95:
            def roar():
                # shockwave: impulso radiale, rivale pesante arretra meno ma visibile
                self.rival.apply_impulse_at_local_point((800, 190))
                for rock, _ in self.rocks:
                    rock.apply_impulse_at_local_point((26, 48))
            self._impulse("ruggito_shockwave", t, roar)
        if t >= 2.05:
            self._impulse("chest_beat", t, lambda: self.rival.apply_impulse_at_local_point((-220, 360)))
        if t >= 2.45:
            self._impulse("victory_bounce", t, lambda: self.aion.apply_impulse_at_local_point((0, 330)))
        # slow-motion cartoon all'impatto, poi tempo pieno
        scale = 0.45 if 0.95 <= t < 1.20 else 1.0
        for _ in range(10):  # 10 substep da 1/240 = 1 frame 24fps
            # gambe che sostengono: compensa 88% gravita' sui root personaggio
            for body in (self.aion, self.rival):
                body.apply_force_at_local_point((0, body.mass * 9.81 * 0.96))
            self.space.step(DT * scale)
        # penetrazione suolo misurata (centro - raggio < 0)
        for body, r in [(self.aion, 0.55), (self.rival, 0.95)] + self.rocks:
            self.max_penetration = max(self.max_penetration, r - body.position.y)
        self.contacts = len(self.space._get_arbiters()) if hasattr(self.space, "_get_arbiters") else self.contacts

    def state(self):
        def squash(body, base=1.0):
            v = body.velocity
            s = max(-0.22, min(0.28, (abs(v.x) * 0.035 + max(0.0, v.y) * 0.02)))
            return base + s, base - s * 0.7  # volume quasi conservato
        return {
            "aion": tuple(self.aion.position), "aion_v": tuple(self.aion.velocity),
            "aion_squash": squash(self.aion),
            "rival": tuple(self.rival.position), "rival_v": tuple(self.rival.velocity),
            "rival_squash": squash(self.rival),
            "mane": [tuple(m.position) for m in self.mane],
            "rocks": [(tuple(r.position), r.angle, rad) for r, rad in self.rocks],
        }


def validazione_teoria():
    """La fisica integrata deve rispettare la teoria, non solo 'sembrare'."""
    out = {}
    # 1) rimbalzo: h2/h1 ~= e^2
    sp = pymunk.Space(); sp.gravity = (0, G)
    # pymunk moltiplica le elasticita' dei due corpi: suolo 1.0, palla e=0.6
    g = pymunk.Segment(sp.static_body, (-5, 0), (5, 0), 0.01); g.elasticity = 1.0; g.friction = 0
    sp.add(g)
    ball, shape = _body(sp, 1, (0, 3.0), 0.2, friction=0, elasticity=0.6)
    peak_after, bounced = 0.0, False
    for _ in range(240 * 3):
        sp.step(DT)
        if ball.velocity.y > 0.5:
            bounced = True
        if bounced:
            peak_after = max(peak_after, ball.position.y - 0.2)
    ratio = peak_after / 2.8
    out["rimbalzo"] = {"e": 0.6, "rapporto_misurato": round(ratio, 3),
                       "teoria_e2": 0.36, "errore_pct": round(abs(ratio - 0.36) / 0.36 * 100, 1)}
    # 2) proiettile: gittata v^2*sin(2a)/g
    sp = pymunk.Space(); sp.gravity = (0, G); sp.damping = 1.0
    ball, shape = _body(sp, 1, (0, 0.2), 0.2, friction=0, elasticity=0)
    shape.filter = pymunk.ShapeFilter(group=9)
    v, ang = 12.0, math.radians(40)
    ball.velocity = (v * math.cos(ang), v * math.sin(ang))
    xmax = 0.0
    for _ in range(240 * 3):
        sp.step(DT)
        xmax = max(xmax, ball.position.x)
        if ball.position.y < 0.2 and ball.velocity.y < 0:
            break
    theory = v * v * math.sin(2 * ang) / 9.81
    out["proiettile"] = {"gittata_m": round(xmax, 2), "teoria_m": round(theory, 2),
                         "errore_pct": round(abs(xmax - theory) / theory * 100, 1)}
    # 3) pendolo catena: periodo 2*pi*sqrt(L/g)
    sp = pymunk.Space(); sp.gravity = (0, G); sp.damping = 1.0
    anchor = pymunk.Body(body_type=pymunk.Body.STATIC); anchor.position = (0, 5)
    bob, _ = _body(sp, 2, (1.2, 3.4), 0.15, friction=0, elasticity=0)
    sp.add(anchor, pymunk.PinJoint(anchor, bob, (0, 0), (0, 0)))
    L = math.hypot(1.2, 1.6)
    crossings, prev_x = [], bob.position.x
    for i in range(240 * 8):
        sp.step(DT)
        if prev_x > 0 >= bob.position.x and bob.velocity.x < 0:
            crossings.append(i * DT)
        prev_x = bob.position.x
    period = (crossings[-1] - crossings[0]) / (len(crossings) - 1) if len(crossings) > 1 else 0
    theory_p = 2 * math.pi * math.sqrt(L / 9.81)
    out["pendolo"] = {"periodo_s": round(period, 3), "teoria_s": round(theory_p, 3),
                      "errore_pct": round(abs(period - theory_p) / theory_p * 100, 1)}
    return out


if __name__ == "__main__":
    print(json.dumps(validazione_teoria(), indent=1))
