"""YouTube research batch for AION: verified claims, 15-min planner, local GPU/QAOA guards.

Sources are YouTube videos found 2027-01-02, cross-checked against official
docs/repos. Hype claims are recorded as rejected, never routed.
No copyrighted content is copied: only production mechanisms are rebuilt.
"""
from __future__ import annotations

import itertools
import math
import random

# --- 1. Verified YouTube findings registry ---------------------------------
VIDEOS = [
    {
        "title": "Free Storyboard Software, Part 2: Export PDF, Animatic and Shots with Ztoryc",
        "url": "https://www.youtube.com/watch?v=0rWXP0fdRzM",
        "lesson": "Storyboard -> PDF + animatic + editing timeline + per-shot scenes with assets inside; naming sh/sc; version locking; Kitsu tracker optional.",
        "official_check": "github.com/matitanimata/ztoryc v0.23.0 release: panels in timeline, assets loaded into exported shots, Export Shots as TNZ, Windows/Linux complete. Free open source (BSD-3-Clause per CGWire pipeline list), fork of Tahoma2D/OpenToonz.",
        "verdict": "integrare-meccanismo",
        "aion_use": "shot package export: naming, animatic timeline, per-shot asset manifest, version lock (planner below). Ztoryc itself = manual PC program, not hosted.",
    },
    {
        "title": "My Stylized Blender NPR Pipeline - NOXIOUS Shot Breakdown",
        "url": "https://www.youtube.com/watch?v=51aK8POWKQA",
        "lesson": "2D illustration as camera-friendly 3D: Grease Pencil + Geometry Nodes curve offset anti line-flicker, camera projection texture paint, Eevee preview / Cycles AOV shadow passes, EXR view layers + line masks + depth in compositor.",
        "official_check": "Blender is GPL free; Grease Pencil, Geometry Nodes, compositor, OpenEXR are native. Eevee needs GPU/OpenGL: in VM blocked, Cycles CPU works.",
        "verdict": "integrare-meccanismo",
        "aion_use": "NPR pass plan per shot: line mask, shadow mask, depth, EXR/AOV manifest; preview low-res, final Cycles CPU / external GPU.",
    },
    {
        "title": "HOW to Animate a SHORT FILM // Filmmaking With Friends",
        "url": "https://www.youtube.com/watch?v=nNSjx10dUio",
        "lesson": "Full pipeline order: organisation, storyboard, animatic, character/prop design, layouts, colour keys, pipeline tests, style guide, backgrounds, rough, cleanup, colour, compositing, music, sound, editing.",
        "official_check": "Matches AION 8-phase pipeline and 15-min manual order; software in video is paid (Adobe/Toon Boom) -> free substitutes only.",
        "verdict": "integrare-ordine-produzione",
        "aion_use": "15-min planner gates: no production shot before animatic + colour keys + pipeline test pass.",
    },
    {
        "title": "4K 50fps Video + Audio in One Go! LTX-2.5 x Wan 2.2 ComfyUI Local Zero-Cost Setup Guide",
        "url": "https://www.youtube.com/watch?v=T-sWw1_OXyA",
        "lesson": "Official ComfyUI templates LTX-2.5 / Wan 2.2, model folder layout, conv VAE fixes VRAM OOM, settings by VRAM tier.",
        "official_check": "ComfyUI docs: Wan 2.2 5B should fit 8GB with native offloading (Wan own CLI says 24GB); LTX-2.5 int8 files ~21.5GB transformer + 15.4GB encoder, full ~66GiB, LTX docs 32GB+ recommended. 'Zero-cost' = software only, GPU electricity/hardware not free.",
        "verdict": "integrare-planner-vram",
        "aion_use": "local template planner by VRAM below; frame formulas Wan 4n+1, LTX 8n+1; never download 66GiB in VM.",
    },
    {
        "title": "Build your own AI MOVIES shot by shot - FREE & LOCAL! (ComfyUI)",
        "url": "https://www.youtube.com/watch?v=YpuSE9hcal8",
        "lesson": "Reference images character+location, 360 scene layout for camera position, pose/storyboard sketch control, then Wan/LTX img2vid.",
        "official_check": "Mechanism matches AION image-first + Seedance reference pack. Qwen Image Edit Apache-2.0; third-party LoRAs need per-file licence check before commercial use.",
        "verdict": "integrare-meccanismo",
        "aion_use": "360 layout plate per recurring environment + pose sketch conditioning in shot package.",
    },
    {
        "title": "QAOA, Step by Step: How It Works and Where It Stands",
        "url": "https://www.youtube.com/watch?v=IFM06tjjP-I",
        "lesson": "Exact 6-qubit Max-Cut simulation; honest status: end of 2026 nobody showed QAOA solving a practical problem better/faster than classical.",
        "official_check": "IBM Quantum docs QAOA tutorial: hybrid quantum-classical, angles optimised classically; multi-objective tutorial states it teaches workflow, not quantum advantage, random sampling ~as good at 40 assets.",
        "verdict": "integrare-con-baseline-classica",
        "aion_use": "split-and-solve scheduler experiment below, always vs exact/classical baseline; QPU never render.",
    },
    {
        "title": "Scaling Quantum Portfolio Optimization to 900 Stocks: QAOA with Split & Solve",
        "url": "https://www.youtube.com/watch?v=WjEezez9OSA",
        "lesson": "Split big problem into 20-variable pieces, small calculated circuits, recombine, repeat; measured vs proven optimum; scaling comes from classical split.",
        "official_check": "Video itself: simulated on laptop, no QPU time, exact solver proves optimum ~30min without quantum. Not an advantage claim.",
        "verdict": "integrare-meccanismo-classico",
        "aion_use": "AION shot/quota scheduling split into small blocks solved exactly/classically first; quantum only experiment.",
    },
]

REJECTED_HYPE = [
    {"claim": "Free unlimited AI video generators, no watermark, no sign-in (YouTube listicles)",
     "why": "HF ZeroGPU quota is 300s/day shared account free; hosted free tiers have quotas/watermarks/non-commercial terms. Unlimited is false."},
    {"claim": "VPN loophole to reset limits",
     "why": "Quota circumvention: forbidden for AION. Never route."},
    {"claim": "MiniMax H3 local workflows for AION production",
     "why": "MiniMax licence excludes EU/Italy (already guarded). Videos useful only for generic segment/history/A-B mechanisms."},
    {"claim": "Free GPU + your own AI API via Colab + ngrok tunnel 24/7",
     "why": "Colab free GPU not guaranteed, sessions capped, terms restrict persistent/hosted use. Manual experiments only, never H24 backbone."},
    {"claim": "LTX 2.3 on 8GB VRAM rivals closed models, 28s dialogue",
     "why": "Old version, Civitai LoRA licence unchecked, low-VRAM preview trick = quality tradeoff. Use LTX-2.5 official Space/planner instead."},
    {"claim": "RunningHub/Seedance consistent characters sponsored workflow",
     "why": "Paid credits ($0.03/s in video), sponsored. Mechanism (same references every scene) already in AION reference pack."},
    {"claim": "QAOA solves NP-hard scheduling now / Azure Quantum advantage",
     "why": "No practical quantum advantage shown (IBM docs + QAOA video). Classical baseline mandatory."},
]


def hype_guard(claim: str) -> dict:
    low = claim.lower()
    banned = ["unlimited", "vpn", "reset limit", "no watermark guaranteed",
              "quantum advantage", "24/7 free gpu", "minimax"]
    hits = [b for b in banned if b in low]
    return {"allowed": not hits, "blocked_terms": hits,
            "reason": "hype/circumvention/EU-licence guard" if hits else "ok, verify official source"}


# --- 2. Fifteen-minute cartoon planner (Ztoryc + short-film order) ----------
def plan_15min(total_s=900, shot_s=5, hero_ratio=0.15, fps=24):
    """Shot package plan for a 15-minute cartoon. Hero shots get GPU quota,
    the rest are layout/pattern/Godot/Blender CPU shots. Animatic first."""
    shots = math.ceil(total_s / shot_s)
    hero = max(1, round(shots * hero_ratio))
    return {
        "total_s": total_s, "shot_s": shot_s, "shots": shots, "fps": fps,
        "hero_gpu_shots": hero, "cpu_layout_shots": shots - hero,
        "naming": "sh001..sh%03d (prefix locked at storyboard creation)" % shots,
        "gates": ["script", "storyboard", "animatic timed to scratch audio",
                  "colour keys", "pipeline test 1 shot", "production",
                  "compositing EXR/AOV", "music+SFX+mix -14 LUFS", "QA contact sheet"],
        "per_shot_package": ["keyframe start/end", "character sheet refs",
                             "environment plate 360 layout", "pose sketch",
                             "camera move (one)", "audio cue", "assets manifest",
                             "version lock"],
        "export": ["storyboard PDF", "animatic video", "editing timeline",
                   "per-shot scenes with assets", "shot spreadsheet"],
        "honest": "900s at benchmark quality is not free-GPU feasible today: "
                  "hero shots only on quota, rest CPU layout/3D; animatic proves timing first.",
    }


def npr_pass_plan(shot_id: str) -> dict:
    """Blender NPR mechanism: passes for painted 2D-in-3D look."""
    return {"shot": shot_id,
            "passes": ["beauty", "line_mask_grease_pencil", "shadow_mask",
                       "depth", "normal", "emission"],
            "format": "OpenEXR multilayer", "preview": "low-res Eevee/Godot (GPU) or Cycles CPU draft",
            "final": "Cycles CPU / external free GPU hero only",
            "anti_flicker": "curve-offset line geometry, constant interpolation on held poses"}


# --- 3. Local ComfyUI VRAM planner + QAOA split-solve vs classical ----------
def comfyui_plan(vram_gb: float) -> dict:
    if vram_gb < 8:
        return {"route": "hosted ZeroGPU LTX/Wan quota + CPU layout",
                "local": None, "note": "no local diffusion video below 8GB VRAM"}
    if vram_gb < 16:
        return {"route": "Wan 2.2 TI2V-5B official ComfyUI template",
                "frames": "4n+1 (49/81/121) 16-24fps", "note": "8GB fit only with native offloading, slow; Wan CLI asks 24GB"}
    if vram_gb < 32:
        return {"route": "LTX-2.5 distilled int8 + conv VAE, or Wan A14B FP8",
                "frames": "LTX 8n+1, Wan 4n+1", "note": "encoder offload; full LTX download ~66GiB, do not fetch in VM"}
    return {"route": "LTX-2.5 full/DFR + Wan A14B", "frames": "8n+1 / 4n+1",
            "note": "32GB+ is LTX documented comfort zone"}


def _cut_value(assign, edges):
    return sum(w for a, b, w in edges if assign[a] != assign[b])


def split_solve_schedule(n=12, block=6, seed=7):
    """Max-Cut toy = shot-to-resource assignment. Exact per block (classical
    split-and-solve from the QAOA video) vs global exact optimum vs random.
    Quantum is not claimed: this is the classical baseline QAOA must beat."""
    rng = random.Random(seed)
    edges = [(i, j, rng.randint(1, 9)) for i in range(n) for j in range(i + 1, n)
             if rng.random() < 0.45]
    # global exact
    best_global, best_assign = -1, None
    for bits in itertools.product([0, 1], repeat=n):
        v = _cut_value(bits, edges)
        if v > best_global:
            best_global, best_assign = v, bits
    # split: optimise each block exactly holding others fixed, iterate
    assign = [0] * n
    for _ in range(4):
        for start in range(0, n, block):
            idx = list(range(start, min(start + block, n)))
            best_local, best_bits = -1, None
            for bits in itertools.product([0, 1], repeat=len(idx)):
                trial = assign[:]
                for k, b in zip(idx, bits):
                    trial[k] = b
                v = _cut_value(trial, edges)
                if v > best_local:
                    best_local, best_bits = v, bits
            for k, b in zip(idx, best_bits):
                assign[k] = b
    split_val = _cut_value(assign, edges)
    rand_best = max(_cut_value([rng.randint(0, 1) for _ in range(n)], edges)
                    for _ in range(2000))
    return {"n": n, "edges": len(edges), "exact_optimum": best_global,
            "split_solve_classical": split_val, "random_2000_best": rand_best,
            "gap_pct": round(100 * (best_global - split_val) / best_global, 2),
            "verdict": "classical split-solve is the baseline; QAOA experiment only if it beats this at equal cost"}
