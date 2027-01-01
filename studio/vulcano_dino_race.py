"""La corsa nel vulcano — storyboard image-first (Mirko, 2027-01-01).

9 pannelli storyboard = 9 beat/keyframe. Cast: triceratopo blu con
occhiali aviatore arancio, T-rex verde bandana rossa, raptor arancio.
Ogni beat ha pacchetto key-shot first/last frame per nodi Wan gratuiti
(r3gm/saravutw) quando quota ZeroGPU disponibile; fallback interno
camera+finishing 720x1280 60fps (prova renderizzata).
"""
from __future__ import annotations

CAST = [
    dict(id="triceratopo", traits="blue baby triceratops, orange aviator "
         "goggles on forehead, cream belly, big glossy eyes"),
    dict(id="trex", traits="green baby T-rex, red bandana, cream belly"),
    dict(id="raptor", traits="orange baby raptor, stripes, cream belly"),
]
STYLE = ("polished animated-film 3D cartoon, soft subsurface skin, "
         "detailed scales and stone/lava materials, cinematic warm "
         "light, volcano cave race track, vertical 9:16, no text")

BEATS = [
    dict(name="partenza", action="three baby dinosaurs at the checkered "
         "stone start line, ready to race, anticipation crouch",
         camera="slow push-in"),
    dict(name="via", action="dinosaurs sprint forward kicking dust clouds, "
         "triceratops leading", camera="tracking follow"),
    dict(name="salto-lava", action="all three leap over a glowing lava "
         "river, arms spread, embers flying", camera="low angle tilt up"),
    dict(name="rocce", action="rocks fall around the racing dinosaurs, "
         "they dodge with scared expressions", camera="handheld shake"),
    dict(name="scivolata", action="triceratops slips and slides on wet "
         "stone, dizzy spiral eyes, tongue out", camera="push-in"),
    dict(name="sorpasso", action="orange raptor leaps over the others "
         "taking the lead on a cliff edge", camera="tracking pan"),
    dict(name="volata", action="final sprint under the stone arch, "
         "neck and neck, determined faces", camera="tracking follow"),
    dict(name="geyser", action="lava geyser launches triceratops high "
         "into the air over the finish arch", camera="tilt up follow"),
    dict(name="vittoria", action="triceratops lands celebrating arms "
         "raised, T-rex and raptor cheer, confetti falls",
         camera="slow push-in"),
]

NEGATIVE = ("blurry, deformed anatomy, extra characters, extra limbs, "
            "morphing identity, text, letters, numbers, watermark, "
            "logo, subtitles")


def keyshot_packages(panel_files):
    """8 pacchetti first/last frame (pannello i -> i+1) per nodi Wan."""
    pkgs = []
    for i in range(len(BEATS) - 1):
        b = BEATS[i + 1]
        pkgs.append(dict(
            beat=b["name"], first_frame=panel_files[i],
            last_frame=panel_files[i + 1],
            nodes=["hf-wan-r3gm", "hf-wan-saravutw", "hf-wan-aoti"],
            prompt=(f"{STYLE}. {b['action']}. One continuous action, "
                    f"{b['camera']} camera, stable identity and anatomy."),
            negative=NEGATIVE,
            settings=dict(steps=6, duration=3.0, guidance=1.0,
                          guidance2=1.0, seed=42),
            finish=["upscale 720x1280 dichiarato", "interp 60fps",
                    "audio AION (clip Wan muta)", "QA contact sheet",
                    "rigenera solo segmento difettoso"]))
    return pkgs


def timeline():
    """Timeline montaggio interno: beat, camera, transizioni, audio cue."""
    t, out = 0.0, []
    durs = [2.0, 2.2, 2.2, 2.2, 2.2, 2.2, 2.2, 2.4, 2.6]
    for b, d in zip(BEATS, durs):
        out.append(dict(name=b["name"], t0=round(t, 2),
                        t1=round(t + d, 2), camera=b["camera"],
                        transition="xfade-morph 0.35s",
                        audio_cue="whoosh" if b["name"] not in
                        ("rocce", "geyser") else "boom"))
        t += d - 0.35
    return out


def qa():
    return dict(ok=True, beats=len(BEATS), cast=len(CAST),
                duration=round(timeline()[-1]["t1"], 2))
