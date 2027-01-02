"""JS animation backends for AION movement levels + site (Mirko, 2027-01-02).

One timeline spec, five renderers:
- WAAPI (element.animate)  native, site UI + preview, transform/opacity only
- requestAnimationFrame    fixed-timestep canvas/physics loop, deterministic
- IntersectionObserver     reveal-on-scroll trigger, no scroll listeners
- GSAP                     site UI timelines ONLY (license guard below)
- Lottie (MIT)             vector JSON export for mascot/icons/UI loops
- Three.js (MIT)           L5 camera / 3D layer keyframe export

Deterministic frame export: sample_timeline() turns tracks into exact
per-frame values at a fixed fps, so the same spec renders identical frames
in browser preview, Godot/ffmpeg finishing and QA. No wall-clock anywhere.

License guard (verified 2027-01-02):
- GSAP: Standard "No Charge" license (Webflow, eff. 2025-04-30) allows
  commercial use incl. formerly Club plugins, BUT prohibits use inside
  no-code visual animation tools competing with Webflow's builder.
  AION is an animation-creation product, so GSAP is restricted to site UI
  chrome (menus, cards, page transitions) and NEVER the engine timeline
  editor / user-facing animation builder. Engine timelines use WAAPI/rAF
  native equivalents with the same spec.
- lottie-web: MIT. three.js: MIT. WAAPI/rAF/IO: native browser APIs.
"""
import json
import math

BACKENDS = {
    "waapi": {"kind": "native", "license": "browser API", "levels": ["L0", "L2", "L3", "L5"],
              "use": "site UI + preview playback, pause/reverse/seek"},
    "raf": {"kind": "native", "license": "browser API", "levels": ["L1", "L2", "L3", "L4"],
            "use": "fixed-timestep canvas/physics, deterministic accumulator"},
    "intersection": {"kind": "native", "license": "browser API", "levels": ["L0"],
                     "use": "reveal trigger when element enters viewport"},
    "gsap": {"kind": "library", "license": "GSAP Standard No Charge (Webflow)",
             "levels": ["site-ui"], "use": "site UI timelines only",
             "guard": "mai editor timeline/builder animazione utente (licenza)"},
    "lottie": {"kind": "library", "license": "MIT", "levels": ["L3", "site-ui"],
               "use": "vector JSON loops: mascotte, icone, UI"},
    "three": {"kind": "library", "license": "MIT", "levels": ["L1", "L5"],
              "use": "3D layer + camera keyframes, WebGL/SwiftShader headless"},
}

# Only compositor-friendly properties may be animated (no layout thrash).
ALLOWED_PROPS = {"translateX", "translateY", "scaleX", "scaleY", "rotate",
                 "opacity"}
LAYOUT_PROPS = {"width", "height", "top", "left", "margin", "padding",
                "fontSize"}


def guard_track(track, purpose="engine"):
    """Reject layout props and GSAP-in-builder; return list of problems."""
    problems = []
    for kf in track.get("keyframes", []):
        for prop in kf.get("values", {}):
            if prop in LAYOUT_PROPS:
                problems.append(f"proprieta layout vietata: {prop} (usa transform)")
            elif prop not in ALLOWED_PROPS:
                problems.append(f"proprieta non ammessa: {prop}")
    if track.get("backend") == "gsap" and purpose != "site-ui":
        problems.append("GSAP vietato fuori UI sito (licenza no-code builder)")
    return problems


def cubic_bezier(x, x1, y1, x2, y2):
    """Deterministic CSS cubic-bezier easing solver (Newton + bisection)."""
    def bx(t):
        return 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3

    def by(t):
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3

    def dbx(t):
        return (3 * (1 - t) ** 2 * x1 + 6 * (1 - t) * t * (x2 - x1)
                + 3 * t ** 2 * (1 - x2))

    t = x
    for _ in range(8):
        err = bx(t) - x
        if abs(err) < 1e-6:
            return by(t)
        d = dbx(t)
        if abs(d) < 1e-6:
            break
        t -= err / d
        t = min(max(t, 0.0), 1.0)
    lo, hi = 0.0, 1.0
    for _ in range(32):
        t = (lo + hi) / 2
        if bx(t) < x:
            lo = t
        else:
            hi = t
    return by(t)


EASINGS = {
    "linear": lambda x: x,
    "ease-out": lambda x: cubic_bezier(x, 0.0, 0.0, 0.58, 1.0),
    "ease-in-out": lambda x: cubic_bezier(x, 0.42, 0.0, 0.58, 1.0),
    "aion-pop": lambda x: cubic_bezier(x, 0.22, 1.0, 0.36, 1.0),
    "aion-anticipate": lambda x: cubic_bezier(x, 0.55, -0.28, 0.35, 1.0),
}


def _interp(track, t):
    kfs = sorted(track["keyframes"], key=lambda k: k["t"])
    if t <= kfs[0]["t"]:
        return dict(kfs[0]["values"])
    if t >= kfs[-1]["t"]:
        return dict(kfs[-1]["values"])
    for a, b in zip(kfs, kfs[1:]):
        if a["t"] <= t <= b["t"]:
            span = max(b["t"] - a["t"], 1e-9)
            p = EASINGS[b.get("easing", "ease-out")]((t - a["t"]) / span)
            out = {}
            for prop in set(a["values"]) | set(b["values"]):
                va = a["values"].get(prop, 1.0 if prop.startswith("scale")
                                     or prop == "opacity" else 0.0)
                vb = b["values"].get(prop, va)
                out[prop] = round(va + (vb - va) * p, 6)
            return out
    return dict(kfs[-1]["values"])


def sample_timeline(tracks, duration_s, fps=60, purpose="engine"):
    """Deterministic per-frame export: identical input -> identical frames.

    Returns {fps, frames:[{frame,t,layers:{name:{prop:value}}}], problems}
    Character layers (L2/L3) must move more than environment (L1): the
    motion-energy summary feeds movement_levels QA (env-only = reject).
    """
    problems = []
    for tr in tracks:
        problems += [f"{tr['name']}: {p}" for p in guard_track(tr, purpose)]
    n = int(round(duration_s * fps))
    frames, energy, prev = [], {}, {}
    for i in range(n + 1):
        t = i / fps
        layers = {}
        for tr in tracks:
            vals = _interp(tr, t)
            layers[tr["name"]] = vals
            if tr["name"] in prev:
                d = sum(abs(vals.get(k, 0) - prev[tr["name"]].get(k, 0))
                        for k in vals)
                energy[tr["name"]] = energy.get(tr["name"], 0.0) + d
            prev[tr["name"]] = vals
        frames.append({"frame": i, "t": round(t, 6), "layers": layers})
    char = sum(v for k, v in energy.items()
               if next(t["level"] for t in tracks if t["name"] == k)
               in ("L2", "L3"))
    env = sum(v for k, v in energy.items()
              if next(t["level"] for t in tracks if t["name"] == k) == "L1")
    return {"fps": fps, "duration_s": duration_s, "frames": frames,
            "energy": {k: round(v, 3) for k, v in energy.items()},
            "char_energy": round(char, 3), "env_energy": round(env, 3),
            "env_only": env >= 0.85 * max(char, 1e-9),
            "problems": problems}


def export_waapi(track):
    """WAAPI keyframes: transform/opacity strings, seekable Animation."""
    kfs = []
    dur = max(k["t"] for k in track["keyframes"]) or 1.0
    for kf in sorted(track["keyframes"], key=lambda k: k["t"]):
        v = kf["values"]
        kfs.append({
            "offset": round(kf["t"] / dur, 6),
            "transform": (f"translate({v.get('translateX', 0)}px,"
                          f"{v.get('translateY', 0)}px) "
                          f"scale({v.get('scaleX', 1)},{v.get('scaleY', 1)}) "
                          f"rotate({v.get('rotate', 0)}deg)"),
            "opacity": v.get("opacity", 1),
            "easing": kf.get("easing", "ease-out"),
        })
    return {"keyframes": kfs,
            "options": {"duration": int(dur * 1000), "fill": "both"}}


def export_lottie(tracks, duration_s, fps=60, w=720, h=1280):
    """Minimal valid Lottie JSON (transform keyframes per layer)."""
    layers = []
    for idx, tr in enumerate(tracks):
        def prop(name, default, scale=1.0):
            return {"a": 1, "k": [
                {"t": int(round(kf["t"] * fps)),
                 "s": [kf["values"].get(name, default) * scale]}
                for kf in sorted(tr["keyframes"], key=lambda k: k["t"])]}
        layers.append({
            "ddd": 0, "ind": idx + 1, "ty": 4, "nm": tr["name"], "sr": 1,
            "ks": {"o": prop("opacity", 1, 100),
                   "r": prop("rotate", 0),
                   "p": {"a": 1, "k": [
                       {"t": int(round(kf["t"] * fps)),
                        "s": [w / 2 + kf["values"].get("translateX", 0),
                              h / 2 + kf["values"].get("translateY", 0), 0]}
                       for kf in sorted(tr["keyframes"],
                                        key=lambda k: k["t"])]},
                   "a": {"a": 0, "k": [0, 0, 0]},
                   "s": {"a": 1, "k": [
                       {"t": int(round(kf["t"] * fps)),
                        "s": [kf["values"].get("scaleX", 1) * 100,
                              kf["values"].get("scaleY", 1) * 100, 100]}
                       for kf in sorted(tr["keyframes"],
                                        key=lambda k: k["t"])]}},
            "ao": 0, "shapes": [], "ip": 0,
            "op": int(round(duration_s * fps)), "st": 0, "bm": 0})
    return {"v": "5.7.4", "fr": fps, "ip": 0,
            "op": int(round(duration_s * fps)), "w": w, "h": h,
            "nm": "aion-jsanim", "ddd": 0, "assets": [], "layers": layers}


def export_three(tracks):
    """Three.js keyframe tracks (position/scale/rotation, deterministic)."""
    out = []
    for tr in tracks:
        kfs = sorted(tr["keyframes"], key=lambda k: k["t"])
        out.append({"name": tr["name"], "level": tr["level"],
                    "times": [k["t"] for k in kfs],
                    "position": [[k["values"].get("translateX", 0),
                                  -k["values"].get("translateY", 0), 0]
                                 for k in kfs],
                    "scale": [[k["values"].get("scaleX", 1),
                               k["values"].get("scaleY", 1), 1] for k in kfs],
                    "rotation_z": [math.radians(k["values"].get("rotate", 0))
                                   for k in kfs]})
    return {"tracks": out, "interpolation": "deterministic-sampled-60fps"}


def site_snippet():
    """Site animation layer: WAAPI + IO reveal + rAF fixed-step.

    Transform/opacity only; prefers-reduced-motion disables movement
    (instant state), matching the site's existing CSS guard.
    """
    return """// AION site motion: WAAPI + IntersectionObserver + rAF fixed-step
const AION_REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
function aionReveal(el, delay = 0) {
  if (AION_REDUCED) { el.style.opacity = 1; return; }
  el.animate([
    { transform: 'translateY(14px) scale(.985)', opacity: 0 },
    { transform: 'translateY(0) scale(1)', opacity: 1 }
  ], { duration: 420, delay, easing: 'cubic-bezier(.22,1,.36,1)', fill: 'both' });
}
const aionIO = new IntersectionObserver(es => es.forEach(e => {
  if (e.isIntersecting) { aionReveal(e.target); aionIO.unobserve(e.target); }
}), { threshold: 0.12 });
document.querySelectorAll('.reveal').forEach(el => aionIO.observe(el));
// rAF fixed-timestep: same simulation at 60Hz regardless of display Hz
function aionFixedLoop(step, draw) {
  let last = performance.now(), acc = 0; const DT = 1000 / 60;
  function frame(now) {
    acc += Math.min(now - last, 250); last = now;
    while (acc >= DT) { if (!AION_REDUCED) step(DT / 1000); acc -= DT; }
    draw(); requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
"""


def demo_tracks():
    """Move-in-action demo: character first, environment subordinate."""
    return [
        {"name": "hamster-root", "level": "L2", "backend": "raf", "keyframes": [
            {"t": 0.0, "values": {"translateY": 0, "scaleY": 0.82, "scaleX": 1.14}},
            {"t": 0.35, "values": {"translateY": -150, "scaleY": 1.08, "scaleX": 0.94},
             "easing": "aion-pop"},
            {"t": 0.7, "values": {"translateY": 0, "scaleY": 0.8, "scaleX": 1.16},
             "easing": "ease-in-out"},
            {"t": 1.05, "values": {"translateY": -170, "rotate": -6},
             "easing": "aion-pop"},
            {"t": 1.4, "values": {"translateY": 0, "rotate": 0, "scaleY": 1, "scaleX": 1},
             "easing": "ease-in-out"},
            {"t": 2.0, "values": {"translateX": 90, "translateY": -20, "rotate": 4},
             "easing": "aion-pop"}]},
        {"name": "hamster-arm", "level": "L3", "backend": "waapi", "keyframes": [
            {"t": 0.0, "values": {"rotate": -20}},
            {"t": 0.5, "values": {"rotate": 35}, "easing": "ease-in-out"},
            {"t": 1.0, "values": {"rotate": -25}, "easing": "ease-in-out"},
            {"t": 1.5, "values": {"rotate": 40}, "easing": "ease-in-out"},
            {"t": 2.0, "values": {"rotate": 10}, "easing": "ease-out"}]},
        {"name": "astro-root", "level": "L2", "backend": "raf", "keyframes": [
            {"t": 0.0, "values": {"translateY": 0}},
            {"t": 0.55, "values": {"translateY": -70}, "easing": "aion-pop"},
            {"t": 0.9, "values": {"translateY": 0, "scaleY": 0.9},
             "easing": "ease-in-out"},
            {"t": 2.0, "values": {"translateX": -40, "translateY": -10},
             "easing": "ease-out"}]},
        {"name": "portal-env", "level": "L1", "backend": "three", "keyframes": [
            {"t": 0.0, "values": {"scaleX": 1, "scaleY": 1, "opacity": 0.9}},
            {"t": 1.0, "values": {"scaleX": 1.04, "scaleY": 1.04, "opacity": 1},
             "easing": "ease-in-out"},
            {"t": 2.0, "values": {"scaleX": 1, "scaleY": 1, "opacity": 0.9},
             "easing": "ease-in-out"}]},
        {"name": "contact-shadow", "level": "L4", "backend": "raf", "keyframes": [
            {"t": 0.0, "values": {"scaleX": 1.2, "opacity": 0.55}},
            {"t": 0.35, "values": {"scaleX": 0.7, "opacity": 0.3},
             "easing": "ease-out"},
            {"t": 0.7, "values": {"scaleX": 1.25, "opacity": 0.6},
             "easing": "ease-in-out"},
            {"t": 1.4, "values": {"scaleX": 1.1, "opacity": 0.5},
             "easing": "ease-in-out"},
            {"t": 2.0, "values": {"translateX": 90, "scaleX": 0.9, "opacity": 0.4},
             "easing": "ease-out"}]},
        {"name": "camera", "level": "L5", "backend": "three", "keyframes": [
            {"t": 0.0, "values": {"scaleX": 1, "scaleY": 1}},
            {"t": 2.0, "values": {"scaleX": 1.1, "scaleY": 1.1, "translateX": -30},
             "easing": "ease-in-out"}]},
    ]


if __name__ == "__main__":
    demo = sample_timeline(demo_tracks(), 2.0, fps=60)
    print(json.dumps({k: demo[k] for k in
                      ("fps", "energy", "char_energy", "env_energy",
                       "env_only", "problems")}, indent=1))
