"""Automated movement render levels L0-L5 (move-in-action).

Mirko's verdict on the acting-leap proof: only the environment moved, and
confusedly. Root cause: static keyframe holds + camera push/shake + long
morphs. Fix: every frame is choreographed in layers, characters move FIRST
and most, environment is subordinate, camera follows the hero root.

L0 Layout/timing   beats, one readable action, anticipation, contact times
L1 Environment     portal pulse, ground ripple, slow parallax (capped)
L2 Body root       trajectory (jump/hop/slide/step), squash-stretch, lean
L3 Limbs/face      arm wave/flap/reach, head bob/tilt, scarf secondary lag
L4 Props/contact   contact shadow synced to height, dust on landing,
                   particles with beat direction, ground squash
L5 Camera/finish   tracking follows hero root (no random shake), push only
                   on hero beat, short smear transitions, vignette/DOF

QA measures motion energy per layer mask and REJECTS:
- environment-only motion (env energy >= character energy)
- frozen character (character energy below threshold)
- confused motion (root velocity sign flips too often / incoherent camera)
"""
import math

LEVELS = {
    "L0": "layout/timing: beats, one action, anticipation, contact times",
    "L1": "environment: portal pulse, ground ripple, slow parallax (capped)",
    "L2": "body root: trajectory, squash-stretch, lean, rotation",
    "L3": "limbs/face: arms, head bob/tilt, scarf secondary lag",
    "L4": "props/contact: shadow synced to height, dust, particles, ground squash",
    "L5": "camera/finish: tracking follows hero, push on hero, smear transitions",
}

# One readable action per beat; contact times drive L4 dust/shadow.
BEATS = [
    {"name": "bounce-jump", "pose": "pose-bounce", "dur": 3.0,
     "action": "hamster jumps twice, arms wave, astronaut hops delayed",
     "contacts": [1.5, 3.0]},
    {"name": "jelly-squash", "pose": "pose-squash", "dur": 3.0,
     "action": "hamster squash-stretch rebound, ground jelly ripple",
     "contacts": [0.75, 1.5, 2.25, 3.0]},
    {"name": "portal-pull", "pose": "pose-pull", "dur": 3.0,
     "action": "portal pulls both, they lean and step back resisting",
     "contacts": [1.0, 2.0, 3.0]},
    {"name": "hero-step", "pose": "pose-hero", "dur": 3.0,
     "action": "hamster steps toward camera, paw wave, astronaut applauds",
     "contacts": [0.6, 1.2, 1.8, 2.4]},
]

# Anchor points per pose (normalized x,y): where each L2/L3 effect acts.
ANCHORS = {
    "pose-bounce": {"hamster": (.30, .55), "head": (.30, .34), "arm_l": (.06, .32),
                    "arm_r": (.52, .36), "scarf": (.26, .56), "astro": (.68, .64),
                    "astro_head": (.68, .53), "portal": (.48, .30), "ground_y": .90},
    "pose-squash": {"hamster": (.38, .64), "head": (.38, .50), "arm_l": (.20, .64),
                    "arm_r": (.56, .62), "scarf": (.28, .64), "astro": (.68, .46),
                    "astro_head": (.68, .34), "portal": (.42, .32), "ground_y": .90},
    "pose-pull": {"hamster": (.42, .64), "head": (.42, .52), "arm_l": (.28, .66),
                  "arm_r": (.56, .66), "scarf": (.34, .66), "astro": (.78, .56),
                  "astro_head": (.78, .43), "portal": (.45, .34), "ground_y": .90},
    "pose-hero": {"hamster": (.38, .60), "head": (.38, .43), "arm_l": (.20, .66),
                  "arm_r": (.55, .66), "scarf": (.30, .62), "astro": (.83, .60),
                  "astro_head": (.83, .46), "portal": (.45, .28), "ground_y": .94},
}

TRANSITION_S = 0.3          # short smear, never a long ghost morph
ENV_CAP_RATIO = 0.85        # env motion must stay below character motion
CHAR_MIN_ENERGY = 1.2       # mean abs frame-diff in character mask
MAX_SIGN_FLIPS_PER_S = 3.0  # above this the root motion reads confused


def _parabola(p):
    """Jump height 0..1 over phase p in [0,1], with anticipation dip."""
    if p < 0.12:
        return -0.18 * math.sin(p / 0.12 * math.pi / 2)      # crouch
    q = (p - 0.12) / 0.88
    return 4 * q * (1 - q)


def _squash(p):
    """Squash factor at landing phase: 1 = neutral, <1 compressed."""
    d = min(p, 1 - p)
    return 1 - 0.28 * math.exp(-(d / 0.07) ** 2)


def choreography(beat_idx, t):
    """Return layer parameters at time t (seconds inside the beat).

    Pure function: the renderer turns these into a mesh-warp displacement
    field + L4 drawings + L5 camera. Amplitudes in normalized frame units.
    """
    beat = BEATS[beat_idx]
    dur = beat["dur"]
    p = min(max(t / dur, 0.0), 1.0)
    c = {"beat": beat["name"], "p": p}
    if beat_idx == 0:      # two jumps
        cyc = (t % 1.5) / 1.5
        h = _parabola(cyc)
        c.update(hamster_dy=-0.16 * h, hamster_dx=0.02 * math.sin(t * 2.1),
                 squash_y=_squash(cyc), squash_x=2 - _squash(cyc),
                 arm_wave=math.sin(t * 9.0), head_bob=math.sin(t * 9.0 - 0.9),
                 scarf_lag=math.sin(t * 9.0 - 1.8),
                 astro_dy=-0.07 * _parabola(((t - 0.18) % 1.5) / 1.5),
                 astro_squash=_squash(((t - 0.18) % 1.5) / 1.5),
                 lean=0.05 * math.sin(t * 4.2), height=max(h, 0.0),
                 portal_pulse=0.01 * math.sin(t * 3.0), ground_ripple=0.006,
                 particle_dir=(0.0, -1.0), cam_push=1.04 + 0.03 * p)
    elif beat_idx == 1:    # jelly squash cycles
        cyc = (t % 0.75) / 0.75
        s = 1 + 0.20 * math.sin(cyc * 2 * math.pi - math.pi / 2) * (1 - 0.3 * p)
        c.update(hamster_dy=0.03 * (1 - s), hamster_dx=0.015 * math.sin(t * 5.0),
                 squash_y=s, squash_x=1 + (1 - s) * 0.8,
                 arm_wave=math.sin(t * 12.0), head_bob=math.sin(t * 12.0 - 0.7),
                 scarf_lag=math.sin(t * 12.0 - 1.6),
                 astro_dy=0.02 * math.sin(t * 8.4), astro_squash=1.0,
                 lean=0.06 * math.sin(t * 6.0), height=max(s - 1, 0.0),
                 portal_pulse=0.012 * math.sin(t * 4.0), ground_ripple=0.016,
                 particle_dir=(0.0, -1.0), cam_push=1.05)
    elif beat_idx == 2:    # portal pull, resist steps
        pull = 0.5 + 0.5 * math.sin(t * 2.1 - 1.2)          # pull strength
        step = math.sin(t * 6.28)                            # resist steps
        c.update(hamster_dy=-0.025 * abs(step), hamster_dx=-0.045 * pull + 0.02 * step,
                 squash_y=1 - 0.08 * abs(step), squash_x=1 + 0.05 * abs(step),
                 arm_wave=math.sin(t * 7.0), head_bob=math.sin(t * 7.0 - 0.8),
                 scarf_lag=-1.0 - 0.4 * math.sin(t * 11.0),  # streams to portal
                 astro_dy=-0.03 * abs(math.sin(t * 6.28 - 0.6)),
                 astro_squash=1.0, lean=-0.16 * pull, height=0.2 * pull,
                 portal_pulse=0.03 * pull, ground_ripple=0.004,
                 particle_dir=(-0.8, -0.6), cam_push=1.06)
    else:                  # hero step toward camera, breathing hold at end
        walk = math.sin(t * 10.5)
        settle = min(p / 0.8, 1.0)
        c.update(hamster_dy=-0.03 * abs(walk) * settle + 0.004 * math.sin(t * 2.0),
                 hamster_dx=0.02 * walk * settle,
                 squash_y=1 - 0.07 * abs(walk) * settle,
                 squash_x=1 + 0.04 * abs(walk) * settle,
                 arm_wave=math.sin(t * 8.0), head_bob=math.sin(t * 8.0 - 0.8),
                 scarf_lag=math.sin(t * 8.0 - 1.7),
                 astro_dy=-0.035 * abs(math.sin(t * 9.0)), astro_squash=1.0,
                 lean=0.05 * walk * settle, height=0.3 * settle,
                 portal_pulse=0.01 * math.sin(t * 3.0), ground_ripple=0.003,
                 particle_dir=(0.0, 1.0),  # confetti falls
                 cam_push=1.04 + 0.10 * settle, hero_scale=1 + 0.10 * settle)
    c.setdefault("hero_scale", 1.0)
    # L5 camera follows the hero root, never random shake
    c["cam_dx"] = -0.45 * c["hamster_dx"]
    c["cam_dy"] = -0.35 * c["hamster_dy"]
    return c


def motion_qa(char_energy, env_energy, face_energy, contact_energy,
              root_sign_flips_per_s, frozen_ratio):
    """Gate: reject environment-only, frozen-character or confused motion."""
    reasons = []
    if char_energy < CHAR_MIN_ENERGY:
        reasons.append(f"personaggi quasi fermi ({char_energy:.2f} < {CHAR_MIN_ENERGY})")
    if env_energy >= ENV_CAP_RATIO * char_energy:
        reasons.append(f"ambiente domina ({env_energy:.2f} >= {ENV_CAP_RATIO}x personaggi {char_energy:.2f})")
    if face_energy < 0.35 * char_energy:
        reasons.append("faccia/arti non recitano abbastanza")
    if contact_energy < 0.25 * char_energy:
        reasons.append("contatto col suolo debole (ombra/polvere/ripple)")
    if root_sign_flips_per_s > MAX_SIGN_FLIPS_PER_S:
        reasons.append(f"movimento confuso: {root_sign_flips_per_s:.1f} inversioni/s")
    if frozen_ratio > 0.05:
        reasons.append(f"frame congelati {frozen_ratio:.0%}")
    return {"pass": not reasons, "reasons": reasons,
            "char": round(char_energy, 3), "env": round(env_energy, 3),
            "face": round(face_energy, 3), "contact": round(contact_energy, 3),
            "env_char_ratio": round(env_energy / max(char_energy, 1e-6), 3)}
