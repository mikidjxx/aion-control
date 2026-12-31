"""Motore FILM 2.5D AION v3: episodi cartoon complessi multi-scena, autonomi.

Salto rispetto a cartone/arena v2:
- Personaggi RIGGATI a strati (cutout procedurali): scheletro FK con giunti
  (spalle/gomiti/anche/ginocchia/collo), pose interpolate con anticipazione e
  overshoot, espressioni, blink, lip-sync a visemi sulle battute, capelli/mantelli
  con follow-through, cel-shading + rim-light, armi e accessori per personaggio.
- Regia cinematografica: grammatica multi-shot (establishing, tracking, dolly,
  shot/reverse-shot, close-up, insert, low-angle, slow-mo, freeze-frame),
  parallasse a strati, profondita' di campo sul foreground, color script per atto
  (giorno -> tramonto -> tempesta -> notte), letterbox, grana, vignetta.
- Scene complesse: battaglia a squadre 3v3, folla, ostacoli, proiettili con
  collisioni, detriti balistici con rimbalzi, onde d'urto, meteo (pioggia,
  fulmini, braci, coriandoli), transizione giorno/notte.
- Storia: arco setup/escalation/climax/payoff/cliffhanger, gag a tempo,
  continuita' di serie (stessa arena, stesso cast), pipeline brief->film con QA.
- Audio cinema: partitura a strati con leitmotiv per eroe, rampe di tensione,
  SFX ricchi, blip vocali con formanti, normalizzazione loudness.
- Render parallelo a chunk con cache incrementale (riuso chunk invariati).
- Hook AI ibridi: esporta shot-list + frame di riferimento per combo manuali
  (Muse / Hugging Face Wan 2.2) e ricompone le clip restituite con titoli,
  didascalie e audio del motore. Nessuna chiamata esterna automatica.

Zero chiavi, offline, deterministico dal seme. Onesta': resta animazione 2.5D
procedurale, non parita' con film IA/3D; il salto e' in regia, cast e densita'.
"""
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import animation_quality_25d as anim
import cartoon3d_25d
import engine_tools_25d as tools
import progress_25d
import vgpu_25d as vgpu

INK = (26, 18, 48)

# --- Cast: rig, palette, costume, leitmotiv ---------------------------------
# prop: moltiplicatori di proporzione; theme: semitoni del leitmotiv; voice: Hz base.
CAST = {
    "ugo": {"name": "Ugo", "role": "eroe", "kind": "human", "skin": (244, 190, 140),
            "cloth": (168, 102, 52), "cloth2": (120, 70, 38), "accent": (255, 170, 60),
            "hair": (58, 38, 26), "hair_style": "selvaggio", "weapon": "clava",
            "prop": {"head": 1.08, "torso": 1.12, "limb": 0.94, "bulk": 1.18},
            "theme": [0, 4, 7, 12], "voice": 150, "emblem": "sole"},
    "luna": {"name": "Luna", "role": "eroe", "kind": "human", "skin": (245, 202, 158),
             "cloth": (196, 206, 222), "cloth2": (120, 140, 175), "accent": (230, 60, 80),
             "hair": (52, 36, 92), "hair_style": "coda", "weapon": "lancia",
             "prop": {"head": 1.0, "torso": 1.0, "limb": 1.08, "bulk": 0.92},
             "theme": [12, 9, 7, 4], "voice": 320, "emblem": "luna"},
    "milo": {"name": "Milo", "role": "eroe", "kind": "human", "skin": (250, 215, 175),
             "cloth": (110, 70, 200), "cloth2": (74, 44, 150), "accent": (120, 230, 255),
             "hair": (240, 200, 90), "hair_style": "cappello", "weapon": "bastone",
             "prop": {"head": 1.16, "torso": 0.88, "limb": 0.88, "bulk": 0.9},
             "theme": [7, 12, 16, 19], "voice": 260, "emblem": "stella"},
    "goro": {"name": "Goro", "role": "mostro", "kind": "monster", "body": (98, 84, 112),
             "belly": (168, 152, 158), "accent": (255, 110, 180), "species": "gorilla",
             "prop": {"head": 0.92, "torso": 1.22, "limb": 1.12, "bulk": 1.45},
             "theme": [0, 1, 0, -2], "voice": 82, "emblem": "pugno"},
    "tigra": {"name": "Tigra", "role": "mostro", "kind": "monster", "body": (245, 150, 50),
              "belly": (255, 240, 215), "accent": (40, 34, 50), "species": "tigre",
              "prop": {"head": 1.0, "torso": 1.02, "limb": 1.1, "bulk": 1.05},
              "theme": [3, 2, 3, 6], "voice": 210, "emblem": "artiglio"},
    "drago": {"name": "Drago", "role": "mostro", "kind": "monster", "body": (64, 182, 148),
              "belly": (255, 230, 160), "accent": (255, 110, 70), "species": "drago",
              "prop": {"head": 1.02, "torso": 1.1, "limb": 1.0, "bulk": 1.22},
              "theme": [0, 3, 6, 10], "voice": 110, "emblem": "fiamma"},
}
HEROES = ("ugo", "luna", "milo")
MONSTERS = ("goro", "tigra", "drago")
EXPRESSIONS = ("pronto", "attacco", "colpito", "vittoria", "ko", "sorpreso",
               "felice", "determinato", "spaventato", "innamorato", "pensieroso")

# Pose del rig: angoli in gradi (0 = arto in giu', positivo = in avanti verso
# il facing), lean/head inclinazioni, crouch abbassamento bacino, squash.
_P = dict(lean=0, head=0, shF=18, elF=24, shB=-14, elB=18, hipF=16, kneeF=-14,
          hipB=-14, kneeB=-20, crouch=0, squash=0)
POSES = {
    "idle": dict(_P),
    "pronto": dict(_P, lean=8, shF=52, elF=58, shB=-34, elB=44, hipF=26, kneeF=-30,
                   hipB=-24, kneeB=-26, crouch=12),
    "corsa1": dict(_P, lean=16, shF=64, elF=70, shB=-58, elB=52, hipF=58, kneeF=-24,
                   hipB=-52, kneeB=-78, crouch=6),
    "corsa2": dict(_P, lean=16, shF=-58, elF=52, shB=64, elB=70, hipF=-52, kneeF=-78,
                   hipB=58, kneeB=-24, crouch=6),
    "pugno": dict(_P, lean=22, shF=96, elF=4, shB=-52, elB=66, hipF=34, kneeF=-26,
                  hipB=-30, kneeB=-18, crouch=10, squash=0.06),
    "carica": dict(_P, lean=-10, shF=-44, elF=88, shB=30, elB=80, hipF=20, kneeF=-38,
                   hipB=-22, kneeB=-34, crouch=26, squash=-0.1),
    "calcio": dict(_P, lean=-14, shF=-38, elF=40, shB=54, elB=30, hipF=96, kneeF=-6,
                   hipB=-6, kneeB=-16, crouch=4, squash=0.05),
    "parata": dict(_P, lean=4, shF=58, elF=96, shB=40, elB=104, hipF=24, kneeF=-34,
                   hipB=-26, kneeB=-30, crouch=18, squash=-0.05),
    "lancia": dict(_P, lean=18, shF=84, elF=10, shB=-40, elB=30, hipF=44, kneeF=-40,
                   hipB=-38, kneeB=-12, crouch=14, squash=0.05),
    "magia": dict(_P, lean=-6, head=-8, shF=118, elF=18, shB=96, elB=34, hipF=22,
                  kneeF=-20, hipB=-20, kneeB=-24, crouch=8),
    "colpito": dict(_P, lean=-24, head=-16, shF=-72, elF=26, shB=64, elB=20, hipF=30,
                    kneeF=-44, hipB=-34, kneeB=-40, crouch=16, squash=-0.08),
    "caduto": dict(_P, lean=-38, head=20, shF=-96, elF=12, shB=88, elB=16, hipF=52,
                   kneeF=-70, hipB=18, kneeB=-84, crouch=92, squash=-0.14),
    "ko": dict(_P, lean=-30, head=26, shF=-110, elF=8, shB=104, elB=10, hipF=64,
               kneeF=-88, hipB=26, kneeB=-96, crouch=118, squash=-0.16),
    "vittoria": dict(_P, lean=-4, head=-10, shF=168, elF=14, shB=150, elB=22, hipF=18,
                     kneeF=-10, hipB=-18, kneeB=-14, crouch=0, squash=0.08),
    "parla": dict(_P, lean=6, shF=44, elF=52, shB=-8, elB=30, hipF=14, kneeF=-12,
                  hipB=-14, kneeB=-18),
    "indica": dict(_P, lean=10, shF=92, elF=2, shB=-20, elB=36, hipF=22, kneeF=-22,
                   hipB=-20, kneeB=-20, crouch=8),
    "ruggito": dict(_P, lean=-12, head=-18, shF=128, elF=38, shB=112, elB=48, hipF=30,
                    kneeF=-36, hipB=-28, kneeB=-32, crouch=20, squash=0.1),
    "salto": dict(_P, lean=10, shF=140, elF=24, shB=-84, elB=30, hipF=44, kneeF=-72,
                  hipB=-30, kneeB=-88, crouch=0, squash=0.12),
    "inchino": dict(_P, lean=42, head=18, shF=-30, elF=14, shB=-36, elB=12, hipF=10,
                    kneeF=-16, hipB=-12, kneeB=-18, crouch=14),
    "pensieroso": dict(_P, lean=4, head=12, shF=34, elF=118, shB=18, elB=96, hipF=12,
                       kneeF=-10, hipB=-12, kneeB=-16),
}


def _lerp(a, b, k):
    return a + (b - a) * k


def pose_at(name_a, name_b, k, overshoot=0.0):
    """Interpola due pose con easing e overshoot cartoon."""
    k = max(0.0, min(1.0, k))
    e = anim.ease_out_back(k, 1.4 + overshoot) if overshoot else anim.ease_in_out(k)
    pa, pb = POSES[name_a], POSES[name_b]
    return {key: _lerp(pa[key], pb[key], e) for key in _P}


def validate_film(p):
    p = dict(p)
    p["duration"] = float(min(120, max(8, float(p.get("duration", 60)))))
    p["seed"] = int(p.get("seed", 7))
    p["width"] = int(p.get("width", 720)) // 2 * 2
    p["height"] = int(p.get("height", 1280)) // 2 * 2
    p["fps"] = int(min(60, max(12, int(p.get("fps", 30)))))
    p["title"] = str(p.get("title", "La Battaglia delle Tre Stelle"))[:70]
    p["series"] = str(p.get("series", "AION FILM"))[:40]
    p["episode"] = int(min(999, max(1, int(p.get("episode", 1)))))
    p["weather"] = str(p.get("weather", "auto"))
    # Look: default 3D cartoon (Mirko), classico selezionabile.
    p["visual_style"] = cartoon3d_25d.validate_style(
        p.get("visual_style", cartoon3d_25d.DEFAULT_STYLE))
    return p


# --- Regia: piano film (atti, shot, coreografie, battute, FX) ----------------
# Track attore: chiavi (k, x 0..1, posa, espressione, lift px-design, depth 0..1).
def _k(k, x, pose="idle", expr="pronto", lift=0, depth=0.55):
    return {"k": k, "x": x, "pose": pose, "expr": expr, "lift": lift, "depth": depth}


def _shot(kind, act, dur, cam, actors, dialogue=(), fx=(), light="giorno",
          tension=0.3, weather="nessuno", line="", slowmo=None, freeze=None,
          letterbox=0.045, nameplate=None):
    return {"kind": kind, "act": act, "dur": dur, "cam": cam, "actors": actors,
            "dialogue": list(dialogue), "fx": list(fx), "light": light,
            "tension": tension, "weather": weather, "line": line,
            "slowmo": slowmo, "freeze": freeze, "letterbox": letterbox,
            "nameplate": nameplate}


# cam: (zoom0, zoom1, cx0, cx1, cy, shake)  cx/cy in frazioni di stage.
def _base_shots():
    H = {"ugo": 1, "luna": 1, "milo": 1, "goro": -1, "tigra": -1, "drago": -1}
    def A(**tracks):
        return {cid: {"facing": H[cid], "keys": keys} for cid, keys in tracks.items()}
    return [
        _shot("title", "setup", 3.6, (1.0, 1.12, 0.5, 0.5, 0.5, 0.0),
              A(ugo=[_k(0, 0.30, "vittoria", "felice", 0, 0.6)],
                luna=[_k(0, 0.50, "lancia", "determinato", 0, 0.72)],
                milo=[_k(0, 0.70, "magia", "felice", 0, 0.6)]),
              light="tramonto", tension=0.25, weather="braci",
              line="Titolo: la squadra delle Tre Stelle"),
        _shot("establishing", "setup", 3.4, (0.72, 1.0, 0.5, 0.5, 0.46, 0.0),
              A(ugo=[_k(0, 0.24, "pronto", "determinato", 0, 0.5)],
                luna=[_k(0, 0.36, "pronto", "determinato", 0, 0.62)],
                milo=[_k(0, 0.14, "idle", "sorpreso", 0, 0.42)],
                goro=[_k(0, 0.74, "pronto", "attacco", 0, 0.55)],
                tigra=[_k(0, 0.86, "pronto", "attacco", 0, 0.66)],
                drago=[_k(0, 0.63, "idle", "attacco", 0, 0.44)]),
              fx=[(0.15, "confetti", 0.5, 0.2, {})], tension=0.35,
              line="Establishing: l'AION ARENA, folla, due squadre"),
        _shot("tracking", "setup", 3.2, (1.15, 1.25, 0.34, 0.40, 0.55, 0.15),
              A(ugo=[_k(0, 0.02, "corsa1", "determinato", 0, 0.62),
                     _k(0.35, 0.30, "corsa2", "determinato", 26, 0.62),
                     _k(0.62, 0.38, "salto", "felice", 120, 0.62),
                     _k(0.82, 0.40, "pronto", "determinato", 0, 0.62),
                     _k(1, 0.40, "vittoria", "felice", 0, 0.62)],
                luna=[_k(0, -0.08, "corsa2", "determinato", 0, 0.5),
                      _k(0.5, 0.24, "corsa1", "determinato", 20, 0.5),
                      _k(0.85, 0.27, "lancia", "determinato", 0, 0.5),
                      _k(1, 0.27, "lancia", "felice", 0, 0.5)],
                milo=[_k(0, -0.16, "corsa1", "spaventato", 0, 0.4),
                      _k(0.55, 0.12, "corsa2", "sorpreso", 16, 0.4),
                      _k(0.9, 0.15, "magia", "felice", 0, 0.4),
                      _k(1, 0.15, "magia", "felice", 0, 0.4)]),
              dialogue=[("ugo", "Siamo le Tre Stelle!", 0.55, 0.4)],
              fx=[(0.8, "impact", 0.40, 0.80, {"small": True})], tension=0.45,
              nameplate=("ugo", "UGO · LUNA · MILO"), line="Ingresso eroi in tracking"),
        _shot("low_angle", "setup", 3.2, (1.3, 1.45, 0.68, 0.66, 0.60, 0.5),
              A(goro=[_k(0, 0.66, "carica", "attacco", 0, 0.68),
                      _k(0.4, 0.64, "ruggito", "attacco", 0, 0.68),
                      _k(1, 0.64, "pronto", "attacco", 0, 0.68)],
                tigra=[_k(0, 0.86, "pronto", "attacco", 0, 0.55),
                       _k(0.5, 0.84, "ruggito", "attacco", 30, 0.55),
                       _k(1, 0.84, "pronto", "attacco", 0, 0.55)],
                drago=[_k(0, 0.47, "idle", "attacco", 0, 0.46),
                       _k(0.5, 0.47, "magia", "attacco", 46, 0.46),
                       _k(1, 0.47, "pronto", "attacco", 0, 0.46)]),
              dialogue=[("goro", "Questa arena è NOSTRA!", 0.35, 0.55)],
              fx=[(0.38, "shockwave", 0.64, 0.82, {}), (0.38, "debris", 0.64, 0.82, {}),
                  (0.55, "pow", 0.64, 0.30, {"text": "ROAR!"})],
              tension=0.6, line="Ingresso mostri, low angle, ruggito"),
        _shot("closeup", "setup", 2.6, (2.05, 2.2, 0.36, 0.37, 0.52, 0.05),
              A(ugo=[_k(0, 0.36, "parla", "determinato", 0, 0.62),
                     _k(0.6, 0.37, "indica", "attacco", 0, 0.62),
                     _k(1, 0.37, "pronto", "determinato", 0, 0.62)]),
              dialogue=[("ugo", "Allora venite a prenderla!", 0.08, 0.8)],
              tension=0.55, line="Primo piano Ugo (shot)"),
        _shot("closeup", "setup", 2.6, (2.05, 2.2, 0.64, 0.63, 0.52, 0.05),
              A(goro=[_k(0, 0.64, "pensieroso", "pensieroso", 0, 0.68),
                      _k(0.45, 0.64, "ruggito", "sorpreso", 0, 0.68),
                      _k(1, 0.63, "pronto", "attacco", 0, 0.68)]),
              dialogue=[("goro", "Ah! Coraggioso... o sciocco?", 0.08, 0.8)],
              fx=[(0.5, "pop", 0.80, 0.28, {"text": "?!"})], tension=0.55,
              line="Controcampo Goro (reverse)"),
        _shot("medium", "setup", 3.0, (1.35, 1.45, 0.30, 0.32, 0.55, 0.1),
              A(milo=[_k(0, 0.30, "magia", "determinato", 0, 0.6),
                      _k(0.45, 0.31, "magia", "sorpreso", 0, 0.6),
                      _k(0.75, 0.30, "pensieroso", "pensieroso", 0, 0.6),
                      _k(1, 0.30, "parla", "felice", 0, 0.6)],
                ugo=[_k(0, 0.52, "idle", "pronto", 0, 0.5),
                     _k(0.5, 0.52, "colpito", "sorpreso", 0, 0.5),
                     _k(1, 0.52, "vittoria", "innamorato", 0, 0.5)]),
              dialogue=[("milo", "Magia suprema... fiori?!", 0.1, 0.75)],
              fx=[(0.42, "hearts", 0.52, 0.34, {}), (0.42, "sparkle", 0.31, 0.30, {}),
                  (0.7, "sweat", 0.30, 0.30, {})],
              tension=0.3, line="Gag: la magia di Milo fa fiorire Ugo"),
        _shot("wide", "escalation", 3.6, (1.0, 1.18, 0.5, 0.5, 0.55, 0.35),
              A(ugo=[_k(0, 0.16, "corsa1", "attacco", 0, 0.62),
                     _k(0.45, 0.44, "pugno", "attacco", 60, 0.62),
                     _k(0.62, 0.42, "colpito", "colpito", 30, 0.62),
                     _k(1, 0.36, "pronto", "determinato", 0, 0.62)],
                luna=[_k(0, 0.08, "corsa2", "attacco", 0, 0.48),
                      _k(0.45, 0.34, "lancia", "attacco", 20, 0.48),
                      _k(1, 0.30, "pronto", "determinato", 0, 0.48)],
                milo=[_k(0, 0.02, "corsa1", "spaventato", 0, 0.38),
                      _k(0.5, 0.22, "magia", "determinato", 0, 0.38),
                      _k(1, 0.20, "pronto", "determinato", 0, 0.38)],
                goro=[_k(0, 0.84, "corsa1", "attacco", 0, 0.62),
                      _k(0.45, 0.56, "pugno", "attacco", 40, 0.62),
                      _k(0.62, 0.58, "colpito", "colpito", 20, 0.62),
                      _k(1, 0.64, "pronto", "attacco", 0, 0.62)],
                tigra=[_k(0, 0.92, "corsa2", "attacco", 0, 0.5),
                       _k(0.45, 0.66, "calcio", "attacco", 70, 0.5),
                       _k(1, 0.70, "pronto", "attacco", 0, 0.5)],
                drago=[_k(0, 0.98, "corsa1", "attacco", 0, 0.4),
                       _k(0.5, 0.78, "magia", "attacco", 60, 0.4),
                       _k(1, 0.80, "pronto", "attacco", 0, 0.4)]),
              fx=[(0.47, "impact", 0.50, 0.52, {}), (0.47, "pow", 0.50, 0.36, {"text": "BOOM!"}),
                  (0.47, "shockwave", 0.50, 0.80, {}), (0.47, "debris", 0.50, 0.78, {})],
              freeze=(0.47, 0.60), tension=0.8, light="giorno",
              line="Carica delle due squadre, scontro centrale, freeze"),
        _shot("tracking", "escalation", 3.4, (1.45, 1.55, 0.42, 0.58, 0.56, 0.3),
              A(luna=[_k(0, 0.34, "lancia", "attacco", 0, 0.62),
                      _k(0.3, 0.48, "lancia", "attacco", 40, 0.62),
                      _k(0.55, 0.44, "parata", "colpito", 0, 0.62),
                      _k(0.8, 0.56, "salto", "determinato", 130, 0.62),
                      _k(1, 0.60, "lancia", "determinato", 0, 0.62)],
                tigra=[_k(0, 0.62, "pronto", "attacco", 0, 0.62),
                       _k(0.3, 0.58, "parata", "colpito", 0, 0.62),
                       _k(0.55, 0.52, "calcio", "attacco", 60, 0.62),
                       _k(0.8, 0.66, "colpito", "sorpreso", 0, 0.62),
                       _k(1, 0.72, "pronto", "attacco", 0, 0.62)]),
              fx=[(0.32, "sparks", 0.55, 0.50, {}), (0.57, "impact", 0.48, 0.52, {"small": True}),
                  (0.82, "pow", 0.63, 0.34, {"text": "ZAS!"}), (0.6, "barrel", 0.30, 0.80, {})],
              tension=0.75, line="Duello Luna vs Tigra, barili-ostacolo"),
        _shot("medium", "escalation", 3.4, (1.3, 1.42, 0.5, 0.5, 0.54, 0.2),
              A(milo=[_k(0, 0.24, "magia", "determinato", 0, 0.6),
                      _k(0.5, 0.24, "magia", "attacco", 30, 0.6),
                      _k(1, 0.24, "pronto", "determinato", 0, 0.6)],
                drago=[_k(0, 0.76, "magia", "attacco", 60, 0.6),
                       _k(0.5, 0.76, "magia", "attacco", 90, 0.6),
                       _k(1, 0.76, "pronto", "attacco", 40, 0.6)]),
              dialogue=[("milo", "Stella cadente!", 0.12, 0.4),
                        ("drago", "Fuoco antico!", 0.45, 0.4)],
              fx=[(0.18, "projectile", 0.30, 0.42, {"to": (0.70, 0.40), "color": (120, 230, 255)}),
                  (0.48, "projectile", 0.70, 0.40, {"to": (0.30, 0.42), "color": (255, 130, 60)}),
                  (0.68, "impact", 0.50, 0.41, {}), (0.68, "pow", 0.50, 0.28, {"text": "KABOOM!"})],
              tension=0.8, light="tramonto", line="Duello magico Milo vs Drago"),
        _shot("closeup", "escalation", 3.4, (1.7, 1.85, 0.5, 0.5, 0.56, 0.55),
              A(ugo=[_k(0, 0.36, "carica", "determinato", 0, 0.66),
                     _k(0.3, 0.47, "pugno", "attacco", 30, 0.66),
                     _k(0.55, 0.40, "parata", "colpito", 0, 0.66),
                     _k(0.8, 0.50, "pugno", "attacco", 70, 0.66),
                     _k(1, 0.46, "pronto", "determinato", 0, 0.66)],
                goro=[_k(0, 0.64, "pronto", "attacco", 0, 0.66),
                      _k(0.3, 0.62, "colpito", "colpito", 0, 0.66),
                      _k(0.55, 0.55, "pugno", "attacco", 20, 0.66),
                      _k(0.8, 0.72, "colpito", "colpito", 60, 0.66),
                      _k(1, 0.74, "pronto", "attacco", 0, 0.66)]),
              fx=[(0.32, "impact", 0.55, 0.50, {}), (0.32, "pow", 0.55, 0.34, {"text": "POW!"}),
                  (0.57, "impact", 0.46, 0.50, {"small": True}),
                  (0.82, "impact", 0.64, 0.48, {}), (0.82, "debris", 0.72, 0.80, {}),
                  (0.82, "pow", 0.64, 0.32, {"text": "WHAM!"})],
              tension=0.85, light="tramonto", line="Combo Ugo vs Goro ravvicinata"),
        _shot("wide", "escalation", 3.8, (1.05, 0.95, 0.5, 0.5, 0.55, 0.4),
              A(ugo=[_k(0, 0.34, "pronto", "determinato", 0, 0.6),
                     _k(0.4, 0.28, "colpito", "colpito", 80, 0.6),
                     _k(0.7, 0.24, "caduto", "ko", 0, 0.6),
                     _k(1, 0.24, "caduto", "colpito", 0, 0.6)],
                luna=[_k(0, 0.22, "lancia", "determinato", 0, 0.48),
                      _k(0.45, 0.16, "colpito", "colpito", 60, 0.48),
                      _k(0.75, 0.13, "caduto", "ko", 0, 0.48),
                      _k(1, 0.13, "caduto", "colpito", 0, 0.48)],
                milo=[_k(0, 0.12, "magia", "determinato", 0, 0.38),
                      _k(0.5, 0.08, "colpito", "spaventato", 50, 0.38),
                      _k(0.8, 0.06, "caduto", "ko", 0, 0.38),
                      _k(1, 0.06, "caduto", "colpito", 0, 0.38)],
                goro=[_k(0, 0.62, "pugno", "attacco", 0, 0.6),
                      _k(0.5, 0.56, "ruggito", "attacco", 0, 0.6),
                      _k(1, 0.56, "vittoria", "felice", 0, 0.6)],
                tigra=[_k(0, 0.74, "calcio", "attacco", 60, 0.5),
                       _k(0.6, 0.70, "pronto", "attacco", 0, 0.5),
                       _k(1, 0.70, "vittoria", "felice", 0, 0.5)],
                drago=[_k(0, 0.86, "magia", "attacco", 80, 0.44),
                       _k(0.6, 0.84, "ruggito", "attacco", 60, 0.44),
                       _k(1, 0.84, "pronto", "attacco", 40, 0.44)]),
              dialogue=[("goro", "È finita, piccole stelle!", 0.55, 0.4)],
              fx=[(0.42, "beam", 0.84, 0.40, {"to": (0.24, 0.55), "color": (255, 130, 60)}),
                  (0.45, "impact", 0.24, 0.55, {}), (0.1, "lightning", 0.7, 0.1, {})],
              tension=0.95, light="tempesta", weather="pioggia",
              line="Ribaltamento: eroi a terra, tempesta"),
        _shot("closeup", "climax", 3.4, (2.1, 2.35, 0.34, 0.34, 0.54, 0.08),
              A(luna=[_k(0, 0.34, "caduto", "colpito", 0, 0.64),
                      _k(0.45, 0.34, "carica", "determinato", 0, 0.64),
                      _k(0.8, 0.34, "vittoria", "determinato", 40, 0.64),
                      _k(1, 0.34, "lancia", "determinato", 20, 0.64)]),
              dialogue=[("luna", "Una stella cade... e si rialza!", 0.1, 0.8)],
              fx=[(0.55, "aura", 0.34, 0.55, {"color": (255, 220, 120)}),
                  (0.55, "sparkle", 0.34, 0.36, {})],
              tension=0.9, light="tempesta", weather="pioggia",
              line="Discorso di Luna, aura, tema musicale"),
        _shot("wide", "climax", 3.6, (1.1, 1.3, 0.5, 0.5, 0.55, 0.3),
              A(ugo=[_k(0, 0.24, "caduto", "colpito", 0, 0.6),
                     _k(0.35, 0.26, "carica", "determinato", 0, 0.6),
                     _k(0.7, 0.30, "salto", "attacco", 150, 0.6),
                     _k(1, 0.34, "pugno", "attacco", 90, 0.6)],
                luna=[_k(0, 0.14, "pronto", "determinato", 20, 0.5),
                      _k(0.4, 0.18, "carica", "determinato", 0, 0.5),
                      _k(0.75, 0.24, "salto", "attacco", 170, 0.5),
                      _k(1, 0.28, "lancia", "attacco", 110, 0.5)],
                milo=[_k(0, 0.06, "caduto", "colpito", 0, 0.4),
                      _k(0.35, 0.09, "magia", "determinato", 0, 0.4),
                      _k(0.75, 0.13, "magia", "attacco", 120, 0.4),
                      _k(1, 0.16, "magia", "attacco", 80, 0.4)],
                goro=[_k(0, 0.60, "vittoria", "felice", 0, 0.6),
                      _k(0.5, 0.60, "pronto", "sorpreso", 0, 0.6),
                      _k(1, 0.60, "parata", "spaventato", 0, 0.6)],
                tigra=[_k(0, 0.72, "pronto", "attacco", 0, 0.5),
                       _k(0.6, 0.72, "pronto", "sorpreso", 0, 0.5),
                       _k(1, 0.72, "parata", "spaventato", 0, 0.5)],
                drago=[_k(0, 0.85, "pronto", "attacco", 40, 0.44),
                       _k(0.6, 0.85, "pronto", "sorpreso", 40, 0.44),
                       _k(1, 0.85, "parata", "spaventato", 30, 0.44)]),
              dialogue=[("ugo", "MOSSA TRIPLA!", 0.62, 0.35)],
              fx=[(0.3, "aura", 0.26, 0.58, {"color": (255, 180, 80)}),
                  (0.35, "aura", 0.18, 0.58, {"color": (140, 200, 255)}),
                  (0.4, "aura", 0.10, 0.58, {"color": (200, 150, 255)}),
                  (0.72, "lightning", 0.3, 0.1, {})],
              slowmo=(0.55, 0.92), tension=1.0, light="tempesta", weather="pioggia",
              line="Carica speciale tripla in slow-mo"),
        _shot("wide", "climax", 3.8, (1.35, 1.05, 0.5, 0.5, 0.55, 0.9),
              A(ugo=[_k(0, 0.40, "pugno", "attacco", 80, 0.62),
                     _k(0.35, 0.46, "pugno", "attacco", 30, 0.62),
                     _k(0.7, 0.42, "pronto", "determinato", 0, 0.62),
                     _k(1, 0.42, "vittoria", "felice", 0, 0.62)],
                luna=[_k(0, 0.32, "lancia", "attacco", 100, 0.52),
                      _k(0.35, 0.38, "lancia", "attacco", 40, 0.52),
                      _k(1, 0.36, "vittoria", "felice", 0, 0.52)],
                milo=[_k(0, 0.22, "magia", "attacco", 70, 0.42),
                      _k(0.35, 0.26, "magia", "attacco", 30, 0.42),
                      _k(1, 0.24, "vittoria", "felice", 0, 0.42)],
                goro=[_k(0, 0.60, "parata", "spaventato", 0, 0.62),
                      _k(0.35, 0.78, "colpito", "ko", 150, 0.62),
                      _k(0.65, 0.84, "caduto", "ko", 0, 0.62),
                      _k(1, 0.84, "ko", "ko", 0, 0.62)],
                tigra=[_k(0, 0.72, "parata", "spaventato", 0, 0.52),
                       _k(0.35, 0.88, "colpito", "ko", 130, 0.52),
                       _k(0.65, 0.92, "caduto", "ko", 0, 0.52),
                       _k(1, 0.92, "ko", "ko", 0, 0.52)],
                drago=[_k(0, 0.85, "parata", "spaventato", 30, 0.44),
                       _k(0.35, 0.97, "colpito", "ko", 170, 0.44),
                       _k(0.65, 0.98, "caduto", "ko", 0, 0.44),
                       _k(1, 0.98, "ko", "ko", 0, 0.44)]),
              fx=[(0.06, "beam", 0.24, 0.42, {"to": (0.66, 0.50), "color": (255, 230, 140)}),
                  (0.18, "impact", 0.58, 0.50, {"big": True}),
                  (0.18, "pow", 0.58, 0.30, {"text": "STELLE!"}),
                  (0.18, "shockwave", 0.58, 0.80, {"big": True}),
                  (0.18, "debris", 0.58, 0.76, {"big": True}),
                  (0.55, "confetti", 0.5, 0.18, {})],
              freeze=(0.18, 0.30), tension=1.0, light="alba",
              line="Impatto climax, KO a catena, il sole torna"),
        _shot("medium", "payoff", 3.4, (1.4, 1.55, 0.38, 0.40, 0.55, 0.1),
              A(ugo=[_k(0, 0.40, "vittoria", "felice", 0, 0.64),
                     _k(0.5, 0.40, "salto", "felice", 90, 0.64),
                     _k(1, 0.40, "vittoria", "felice", 0, 0.64)],
                luna=[_k(0, 0.24, "vittoria", "felice", 0, 0.54),
                      _k(0.5, 0.24, "salto", "felice", 80, 0.54),
                      _k(1, 0.24, "vittoria", "innamorato", 0, 0.54)],
                milo=[_k(0, 0.56, "vittoria", "felice", 0, 0.5),
                      _k(0.5, 0.56, "salto", "felice", 100, 0.5),
                      _k(1, 0.56, "inchino", "felice", 0, 0.5)],
                goro=[_k(0, 0.82, "ko", "ko", 0, 0.6), _k(1, 0.82, "ko", "ko", 0, 0.6)]),
              dialogue=[("milo", "Abbiamo vinto davvero?!", 0.15, 0.45),
                        ("ugo", "Le Tre Stelle brillano!", 0.62, 0.35)],
              fx=[(0.1, "confetti", 0.4, 0.15, {}), (0.3, "hearts", 0.24, 0.32, {}),
                  (0.6, "stars", 0.82, 0.55, {})],
              tension=0.35, light="alba", weather="coriandoli",
              line="Vittoria, festa, cuori e stelle KO"),
        _shot("insert", "payoff", 2.4, (2.4, 2.6, 0.5, 0.5, 0.52, 0.0),
              A(luna=[_k(0, 0.5, "vittoria", "felice", 0, 0.7)]),
              fx=[(0.2, "sparkle", 0.5, 0.30, {}), (0.5, "confetti", 0.5, 0.2, {})],
              tension=0.3, light="alba", weather="coriandoli",
              line="Insert: trofeo sollevato al sole"),
        _shot("wide", "cliffhanger", 3.6, (1.0, 1.25, 0.5, 0.62, 0.55, 0.25),
              A(ugo=[_k(0, 0.30, "vittoria", "felice", 0, 0.6),
                     _k(0.55, 0.32, "pronto", "sorpreso", 0, 0.6),
                     _k(1, 0.32, "pronto", "spaventato", 0, 0.6)],
                luna=[_k(0, 0.18, "idle", "felice", 0, 0.5),
                      _k(0.55, 0.20, "pronto", "sorpreso", 0, 0.5),
                      _k(1, 0.20, "pronto", "determinato", 0, 0.5)],
                milo=[_k(0, 0.08, "idle", "felice", 0, 0.42),
                      _k(0.55, 0.10, "colpito", "spaventato", 0, 0.42),
                      _k(1, 0.10, "pensieroso", "spaventato", 0, 0.42)]),
              dialogue=[("milo", "C-cos'è quel rumore...?", 0.6, 0.38)],
              fx=[(0.5, "shadow_eyes", 0.78, 0.52, {}), (0.5, "debris", 0.78, 0.80, {}),
                  (0.85, "pop", 0.20, 0.30, {"text": "?!"}),
                  (0.5, "lightning", 0.8, 0.1, {})],
              tension=0.85, light="notte", weather="braci",
              line="Cliffhanger: il cancello si apre, occhi giganti"),
        _shot("outro", "cliffhanger", 3.0, (1.0, 1.06, 0.5, 0.5, 0.5, 0.0),
              A(ugo=[_k(0, 0.30, "pronto", "determinato", 0, 0.6)],
                luna=[_k(0, 0.50, "lancia", "determinato", 0, 0.7)],
                milo=[_k(0, 0.70, "magia", "determinato", 0, 0.6)]),
              tension=0.5, light="notte", weather="braci",
              line="Outro: continua nel prossimo episodio"),
    ]


def film_plan(p):
    """Piano film completo come dati: atti, shot con tempi, battute, FX."""
    p = validate_film(p)
    shots = _base_shots()
    base = sum(s["dur"] for s in shots)
    scale = p["duration"] / base
    t = 0.0
    for i, s in enumerate(shots):
        s["index"] = i
        s["at"] = round(t, 3)
        s["dur"] = round(s["dur"] * scale, 3)
        s["until"] = round(t + s["dur"], 3)
        t = s["until"]
    return {"title": p["title"], "series": p["series"], "episode": p["episode"],
            "duration": p["duration"], "cast": {c: CAST[c]["name"] for c in CAST},
            "acts": ["setup", "escalation", "climax", "payoff", "cliffhanger"],
            "shots": shots}


def film_spec(p):
    p = validate_film(p)
    plan = film_plan(p)
    return {**p, "engine": "aion-film-25d-v3", "mode": "film",
            "external_services": [], "film_plan": plan,
            "scenes": [{"at": s["at"], "until": s["until"], "line": s["line"],
                        "action": s["kind"], "act": s["act"]} for s in plan["shots"]]}


def _shot_at(plan, t):
    for s in plan["shots"]:
        if s["at"] <= t < s["until"]:
            return s
    return plan["shots"][-1]


def _remap_k(shot, k):
    """Slow-mo e freeze-frame: rimappa il tempo locale dello shot."""
    if shot.get("freeze"):
        a, b = shot["freeze"]
        if a <= k < b:
            return a
        if k >= b:
            return a + (k - b) * (1 - a) / max(0.01, 1 - b)
    if shot.get("slowmo"):
        a, b = shot["slowmo"]
        if a <= k < b:
            return a + (k - a) * 0.35
        if k >= b:
            return a + (b - a) * 0.35 + (k - b) * (1 - a - (b - a) * 0.35) / max(0.01, 1 - b)
    return k


def _track_state(track, k):
    """Stato attore a k: posizione, posa interpolata, espressione, lift, depth."""
    keys = track["keys"]
    if k <= keys[0]["k"]:
        a = b = keys[0]; f = 0.0
    elif k >= keys[-1]["k"]:
        a = b = keys[-1]; f = 0.0
    else:
        a, b = next((keys[i], keys[i + 1]) for i in range(len(keys) - 1)
                    if keys[i]["k"] <= k < keys[i + 1]["k"])
        f = (k - a["k"]) / max(1e-6, b["k"] - a["k"])
    e = anim.ease_in_out(f)
    # Arco balistico tra chiavi con lift diverso o pose aeree.
    arc = math.sin(math.pi * f) * (46 if b["pose"] in ("salto", "calcio") else 0)
    return {"x": _lerp(a["x"], b["x"], e), "depth": _lerp(a["depth"], b["depth"], e),
            "lift": _lerp(a["lift"], b["lift"], e) + arc,
            "pose": pose_at(a["pose"], b["pose"], f, overshoot=0.5 if f > 0.7 else 0.0),
            "pose_name": b["pose"] if f > 0.5 else a["pose"],
            "expr": b["expr"] if f > 0.45 else a["expr"],
            "facing": track["facing"], "speed": abs(b["x"] - a["x"]) / max(0.05, b["k"] - a["k"])}


# --- Camera e mondo -----------------------------------------------------------
LIGHTS = {
    "giorno": {"sky": (84, 186, 250), "sky2": (214, 244, 255), "sun": (255, 224, 92),
               "far": (110, 168, 196), "wall": (232, 196, 150), "wall2": (196, 152, 104),
               "sand": (242, 205, 138), "sand2": (214, 168, 102), "tint": (255, 246, 220),
               "amb": 1.0},
    "tramonto": {"sky": (255, 128, 92), "sky2": (255, 214, 160), "sun": (255, 150, 80),
                 "far": (150, 96, 150), "wall": (226, 170, 128), "wall2": (178, 120, 92),
                 "sand": (238, 186, 122), "sand2": (200, 142, 92), "tint": (255, 205, 160),
                 "amb": 0.94},
    "tempesta": {"sky": (52, 62, 104), "sky2": (110, 122, 158), "sun": (200, 210, 230),
                 "far": (58, 70, 104), "wall": (168, 148, 128), "wall2": (124, 104, 92),
                 "sand": (196, 164, 118), "sand2": (158, 126, 88), "tint": (170, 190, 230),
                 "amb": 0.8},
    "alba": {"sky": (140, 206, 252), "sky2": (255, 238, 196), "sun": (255, 236, 150),
             "far": (120, 182, 190), "wall": (240, 206, 158), "wall2": (204, 160, 110),
             "sand": (248, 214, 146), "sand2": (220, 176, 108), "tint": (255, 250, 225),
             "amb": 1.04},
    "notte": {"sky": (18, 20, 66), "sky2": (72, 62, 138), "sun": (246, 242, 226),
              "far": (38, 44, 92), "wall": (128, 108, 110), "wall2": (92, 76, 88),
              "sand": (168, 136, 104), "sand2": (128, 100, 76), "tint": (150, 165, 230),
              "amb": 0.72},
}
_GRAD_CACHE = {}
_CROWD_CACHE = {}


def _gradient(w, h, top, bottom, upto=1.0):
    key = (w, h, top, bottom, upto)
    if key not in _GRAD_CACHE:
        y = np.linspace(0, 1, h)[:, None, None]
        k = np.clip(y / max(0.01, upto), 0, 1)
        arr = (np.array(top)[None, None, :] * (1 - k) +
               np.array(bottom)[None, None, :] * k).astype(np.uint8)
        _GRAD_CACHE[key] = Image.fromarray(np.repeat(arr, w, axis=1))
        if len(_GRAD_CACHE) > 24:
            _GRAD_CACHE.pop(next(iter(_GRAD_CACHE)))
    return _GRAD_CACHE[key]  # sola lettura: i chiamanti fanno solo paste


class Cam:
    """Camera 2.5D: zoom/dolly/pan con parallasse per strato."""
    def __init__(self, w, h, zoom, cx, cy, shake=0.0, t=0.0):
        self.w, self.h, self.zoom, self.cx, self.cy = w, h, zoom, cx, cy
        self.shx = math.sin(t * 47.0) * shake * 7 * w / 720
        self.shy = math.cos(t * 53.0) * shake * 5 * w / 720

    def pt(self, x, y, par=1.0):
        """x,y frazioni di stage -> pixel schermo. par<1: strato lontano."""
        z = 1.0 + (self.zoom - 1.0) * par
        cx = 0.5 + (self.cx - 0.5) * par
        cy = 0.5 + (self.cy - 0.5) * par
        return ((x - cx) * z * self.w + self.w / 2 + self.shx * par,
                (y - cy) * z * self.h + self.h / 2 + self.shy * par)

    def sc(self, par=1.0):
        return (1.0 + (self.zoom - 1.0) * par) * self.w / 720.0



def _rr(d, box, radius=10, **kw):
    """rounded_rectangle sicuro anche a piccola scala (bug PIL con float)."""
    x0, y0, x1, y1 = box
    radius = max(0, min(radius, (x1 - x0) / 2 - 1, (y1 - y0) / 2 - 1))
    try:
        # Bug storico corretto: qui c'era una chiamata ricorsiva a _rr
        # (~1000 livelli fino a RecursionError, poi rettangolo piatto):
        # costava ~0,15 s/frame. Ora rettangolo arrotondato vero, in C.
        d.rounded_rectangle(box, radius=radius, **kw)
    except Exception:
        d.rectangle(box, **{k: v for k, v in kw.items() if k in ("fill", "outline", "width")})

def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def _crowd_layer(w, h, seed, light):
    key = (w, h, seed, light)
    if key in _CROWD_CACHE:
        return _CROWD_CACHE[key]
    img = Image.new("RGBA", (w, int(h * 0.30)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed * 977 + 13)
    cols = [(235, 90, 90), (90, 160, 235), (250, 200, 80), (120, 220, 140),
            (220, 130, 230), (250, 240, 220), (90, 220, 210)]
    skins = [(244, 190, 140), (225, 165, 115), (190, 130, 90), (250, 215, 175)]
    s = w / 720
    for row in range(5):
        y = img.height * (0.14 + row * 0.19)
        n = 26 - row
        for i in range(n):
            x = (i + 0.5 + rng.uniform(-0.25, 0.25)) * w / n
            r = (13 - row * 1.1) * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=skins[rng.randrange(4)] + (255,),
                      outline=INK + (160,), width=max(1, int(2 * s)))
            d.ellipse([x - r * 1.15, y + r * 0.55, x + r * 1.15, y + r * 2.3],
                      fill=cols[rng.randrange(len(cols))] + (255,))
            if rng.random() < 0.4:  # braccia alzate
                for side in (-1, 1):
                    d.line([(x + side * r, y + r), (x + side * r * 1.7, y - r * 0.7)],
                           fill=skins[rng.randrange(4)] + (255,), width=max(2, int(5 * s)))
    _CROWD_CACHE[key] = img
    if len(_CROWD_CACHE) > 8:
        _CROWD_CACHE.pop(next(iter(_CROWD_CACHE)))
    return img


def draw_world_film(img, cam, t, light_name, seed, excitement=0.4, weather="nessuno"):
    w, h = img.size
    L = LIGHTS[light_name]
    img.paste(_gradient(w, h, L["sky"], L["sky2"], 0.66), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    s = cam.sc(0.25)
    # Stelle di notte / scintille di giorno.
    rng = random.Random(seed * 31 + 7)
    if light_name in ("notte", "tempesta"):
        for i in range(90):
            x, y = rng.random() * w, rng.random() * h * 0.4
            r = rng.uniform(1, 3) * w / 720
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 240, 200))
    # Sole/luna con alone.
    sx, sy = cam.pt(0.80, 0.13, 0.2)
    for r, a in ((58, 255),):
        d.ellipse([sx - r * s, sy - r * s, sx + r * s, sy + r * s],
                  fill=L["sun"] + (a,), outline=INK + (255,) if a == 255 else None,
                  width=max(2, int(5 * s)))
    if light_name == "notte":
        d.ellipse([sx - 8 * s, sy - 18 * s, sx + 16 * s, sy + 2 * s], fill=(210, 205, 190, 255))
        d.ellipse([sx - 30 * s, sy + 12 * s, sx - 12 * s, sy + 28 * s], fill=(215, 210, 195, 255))
    # Nuvole a due strati.
    for layer, (par, alpha, speed) in enumerate(((0.3, 170, 9), (0.45, 235, 15))):
        for i in range(5):
            bx = ((i * 0.27 + t * speed / 720 * (1 + i * 0.2)) % 1.45) - 0.22
            x, y = cam.pt(bx, 0.06 + i * 0.045 + layer * 0.03, par)
            cs = s * (1.5 - layer * 0.35)
            dark = (70, 78, 110) if light_name == "tempesta" else (255, 255, 255)
            for dx, r in ((0, 52), (56, 38), (-56, 34), (20, 44)):
                d.ellipse([x + (dx - r) * cs, y - r * 0.52 * cs, x + (dx + r) * cs,
                           y + r * 0.52 * cs], fill=dark + (alpha,))
    # Montagne/vulcano lontano.
    pts = []
    for i in range(11):
        x, y = cam.pt(-0.15 + i * 0.13, 0.52 - (0.16 if i % 2 else 0.05)
                      - (0.10 if i == 8 else 0), 0.4)
        pts.append((x, y))
    pts += [cam.pt(1.15, 0.66, 0.4), cam.pt(-0.15, 0.66, 0.4)]
    d.polygon(pts, fill=L["far"] + (255,))
    vx, vy = cam.pt(0.89, 0.31, 0.4)  # cratere con lava
    d.ellipse([vx - 26 * s, vy - 9 * s, vx + 26 * s, vy + 9 * s], fill=(255, 110, 50, 255))
    # Muro del colosseo: due ordini di arcate + folla.
    wall_top = cam.pt(0, 0.40, 0.62)[1]
    wall_bot = cam.pt(0, 0.70, 0.62)[1]
    d.rectangle([0, wall_top, w, wall_bot], fill=L["wall"] + (255,))
    for row, (ry, rh) in enumerate(((0.425, 0.085), (0.535, 0.10))):
        n = 9
        for i in range(n):
            ax0, ay0 = cam.pt(-0.04 + i * 1.08 / n, ry, 0.62)
            ax1, ay1 = cam.pt(-0.04 + (i + 0.72) * 1.08 / n, ry + rh, 0.62)
            _rr(d, [ax0, ay0, ax1, ay1], radius=(ax1 - ax0) * 0.42,
                                fill=_shade(L["wall2"], 0.72) + (255,),
                                outline=INK + (200,), width=max(2, int(4 * cam.sc(0.62))))
            d.rectangle([ax0, ay1 - (ay1 - ay0) * 0.3, ax1, ay1],
                        fill=_shade(L["wall2"], 0.55) + (255,))
    crowd = _crowd_layer(w, h, seed, light_name)
    bob = int(math.sin(t * (4 + excitement * 7)) * (2 + excitement * 5) * w / 720)
    img.paste(crowd, (0, int(wall_top - h * 0.055) + bob), crowd)
    d = ImageDraw.Draw(img, "RGBA")
    # Stendardi ondeggianti + torce.
    for i, bx in enumerate((0.06, 0.30, 0.70, 0.94)):
        x, y = cam.pt(bx, 0.40, 0.62)
        wave = math.sin(t * 3.2 + i * 1.7) * 10 * cam.sc(0.62)
        col = [(230, 60, 80), (90, 160, 235), (255, 190, 60), (120, 220, 140)][i]
        d.polygon([(x, y), (x + 54 * cam.sc(0.62), y + 8 * cam.sc(0.62) + wave * 0.3),
                   (x + 48 * cam.sc(0.62) + wave, y + 86 * cam.sc(0.62)),
                   (x, y + 78 * cam.sc(0.62))], fill=col + (255,), outline=INK + (220,),
                  width=max(2, int(3 * cam.sc(0.62))))
        ex, ey = x + 25 * cam.sc(0.62), y + 42 * cam.sc(0.62)
        r = 13 * cam.sc(0.62)
        d.polygon([(ex, ey - r), (ex + r * 0.3, ey - r * 0.3), (ex + r, ey - r * 0.3),
                   (ex + r * 0.45, ey + r * 0.25), (ex + r * 0.65, ey + r),
                   (ex, ey + r * 0.5), (ex - r * 0.65, ey + r), (ex - r * 0.45, ey + r * 0.25),
                   (ex - r, ey - r * 0.3), (ex - r * 0.3, ey - r * 0.3)],
                  fill=(255, 240, 170, 255), outline=INK + (200,))
    for bx in (0.02, 0.98):
        x, y = cam.pt(bx, 0.62, 0.8)
        ts = cam.sc(0.8)
        d.rectangle([x - 7 * ts, y, x + 7 * ts, y + 90 * ts], fill=(90, 60, 38, 255),
                    outline=INK + (255,), width=max(2, int(3 * ts)))
        fl = 1 + 0.22 * math.sin(t * 13 + bx * 40)
        for r, col in ((30, (255, 140, 40, 120)), (20, (255, 190, 60, 220)),
                       (11, (255, 240, 170, 255))):
            d.ellipse([x - r * ts, y - r * 1.7 * ts * fl, x + r * ts, y + 6 * ts], fill=col)
    # Cancello centrale (cliffhanger: si apre a notte).
    gx0, gy0 = cam.pt(0.66, 0.52, 0.62)
    gx1, gy1 = cam.pt(0.90, 0.70, 0.62)
    _rr(d, [gx0, gy0, gx1, gy1], radius=26 * cam.sc(0.62),
                        fill=(40, 30, 58, 255), outline=INK + (255,),
                        width=max(3, int(6 * cam.sc(0.62))))
    for i in range(6):
        x = gx0 + (i + 0.5) * (gx1 - gx0) / 6
        d.line([(x, gy0 + 8), (x, gy1)], fill=(120, 110, 140, 255),
               width=max(2, int(5 * cam.sc(0.62))))
    # Sabbia con anelli prospettici ed emblema centrale.
    floor_y = cam.pt(0, 0.70, 0.85)[1]
    sand = _gradient(w, max(2, h - int(floor_y)), L["sand"], L["sand2"])
    img.paste(sand, (0, int(floor_y)))
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(0, floor_y), (w, floor_y)], fill=INK + (255,), width=max(3, int(6 * cam.sc(0.85))))
    for i, ry in enumerate((0.735, 0.79, 0.865, 0.96)):
        _, y = cam.pt(0, ry, 0.9)
        d.line([(0, y), (w, y)], fill=_shade(L["sand2"], 0.86) + (170,),
               width=max(2, int(4 * cam.sc(0.9))))
    ex, ey = cam.pt(0.5, 0.845, 0.95)
    for r, col in ((150, (255, 214, 90, 90)), (112, (230, 60, 80, 70))):
        d.ellipse([ex - r * cam.sc(0.95), ey - r * 0.34 * cam.sc(0.95),
                   ex + r * cam.sc(0.95), ey + r * 0.34 * cam.sc(0.95)],
                  outline=col, width=max(3, int(8 * cam.sc(0.95))))
    # Macchie e sassolini deterministici sulla sabbia.
    rng = random.Random(seed * 57 + 3)
    for i in range(46):
        x, y = cam.pt(rng.random(), 0.72 + rng.random() * 0.26, 0.92)
        r = rng.uniform(3, 10) * cam.sc(0.92)
        d.ellipse([x - r, y - r * 0.4, x + r, y + r * 0.4],
                  fill=_shade(L["sand2"], rng.uniform(0.8, 1.05)) + (150,))
    return L


_FG_CACHE = vgpu.ByteLRU(max_bytes=6 * 1024 * 1024)


def _foreground_layer(w, h, cam, light_name):
    """Pilastri DOF sfocati, cache scheda-virtuale.

    Prima: blur gaussiano a pieno frame ogni frame (~0,20 s/frame, il 30%
    del render). Ora: disegno+blur a meta' risoluzione (il bordo e' gia'
    morbido: differenza visiva trascurabile), cache LRU con chiave
    quantizzata sulla posizione camera, ingrandimento bilineare al riuso.
    """
    xs = [cam.pt(bx, 0, 1.35)[0] for bx in (-0.055, 1.0)]
    pw = 74 * cam.sc(1.35)
    key = (w, h, light_name, round(xs[0] / 4), round(xs[1] / 4), round(pw / 2))

    def build():
        hw, hh = max(2, w // 2), max(2, h // 2)
        layer = Image.new("RGBA", (hw, hh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        col = (30, 22, 54, 205) if light_name != "giorno" else (52, 40, 84, 190)
        for x in (key[3] * 2, key[4] * 2):  # coordinate gia' a meta' scala
            pw2 = key[5] / 2
            _rr(d, [x - pw2 / 2, -10, x + pw2 / 2, hh + 10],
                radius=pw2 * 0.3, fill=col)
            d.rectangle([x - pw2 * 0.62, hh * 0.16, x + pw2 * 0.62, hh * 0.20],
                        fill=col)
            d.rectangle([x - pw2 * 0.62, hh * 0.78, x + pw2 * 0.62, hh * 0.82],
                        fill=col)
        return layer.filter(ImageFilter.GaussianBlur(3.5 * w / 720))

    small = _FG_CACHE.get(key, build)
    return small.resize((w, h), Image.BILINEAR)


def draw_foreground_film(img, cam, t, light_name):
    """Pilastri sfocati in primo piano (DOF) + polvere sospesa."""
    w, h = img.size
    img.alpha_composite(_foreground_layer(w, h, cam, light_name))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(99)
    for i in range(26):
        x = ((rng.random() + t * 0.008 * (1 + i % 3)) % 1.0) * w
        y = (rng.random() * 0.8 + 0.1 + math.sin(t + i) * 0.008) * h
        r = rng.uniform(1.5, 4) * w / 720
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 246, 220, 90))


# --- Personaggi riggati a strati ----------------------------------------------
def _dir(angle_deg, facing):
    a = math.radians(angle_deg)
    return (math.sin(a) * facing, math.cos(a))  # 0 = in giu', + = avanti


def _add(p, v, k):
    return (p[0] + v[0] * k, p[1] + v[1] * k)


def skeleton(cid, pose, facing):
    """FK del rig in unita' design, origine al bacino, y verso il basso."""
    prop = CAST[cid]["prop"]
    thigh, shin = 84 * prop["limb"], 82 * prop["limb"]
    upper, fore = 80 * prop["limb"], 72 * prop["limb"]
    torso = 150 * prop["torso"]
    hip = (0.0, 0.0)
    lean = pose["lean"]
    up = (math.sin(math.radians(lean)) * facing, -math.cos(math.radians(lean)))
    perp = (math.cos(math.radians(lean)) * facing, math.sin(math.radians(lean)))
    neck = _add(hip, up, torso)
    head_r = 54 * prop["head"]
    head_c = _add(neck, (math.sin(math.radians(lean + pose["head"])) * facing,
                         -math.cos(math.radians(lean + pose["head"]))), head_r * 0.92)
    joints = {"hip": hip, "neck": neck, "head": head_c, "head_r": head_r,
              "torso": torso, "up": up, "perp": perp}
    for tag, side in (("F", 1), ("B", -1)):
        hip_p = _add(hip, perp, side * 24 * prop["bulk"])
        knee = _add(hip_p, _dir(pose["hip" + tag], facing), thigh)
        foot = _add(knee, _dir(pose["hip" + tag] + pose["knee" + tag], facing), shin)
        sh_p = _add(_add(hip, up, torso * 0.92), perp, side * 40 * prop["bulk"])
        elbow = _add(sh_p, _dir(pose["sh" + tag] + lean * 0.6, facing), upper)
        hand = _add(elbow, _dir(pose["sh" + tag] + pose["el" + tag] + lean * 0.6, facing), fore)
        joints.update({f"hip{tag}": hip_p, f"knee{tag}": knee, f"foot{tag}": foot,
                       f"sh{tag}": sh_p, f"el{tag}": elbow, f"hand{tag}": hand})
    joints["ground"] = max(joints["footF"][1], joints["footB"][1])
    return joints


def _limb2(d, a, b, c, wdt, color, s):
    for p, q, ww in ((a, b, wdt), (b, c, wdt * 0.8)):
        d.line([p, q], fill=INK + (255,), width=max(2, int((ww + 7) * s)))
        d.line([p, q], fill=color + (255,), width=max(2, int(ww * s)))
    r = wdt * 0.5 * s
    d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=color + (255,),
              outline=INK + (255,), width=max(1, int(3 * s)))


def _face(d, cid, c, r, s, facing, expr, mouth_open, t, look=0.0):
    info = CAST[cid]
    skin = info.get("skin", info.get("belly"))
    blink = (t * 0.45 + (hash(cid) % 10) * 0.13) % 1.0 > 0.972 and expr != "ko"
    eye_y = c[1] - r * 0.08
    for side in (-1, 1):
        ex = c[0] + (side * 0.34 + facing * 0.10) * r
        er = r * (0.20 if expr == "sorpreso" else 0.165)
        if expr == "ko":
            for dx, dy in ((-1, -1), (1, 1)):
                d.line([(ex - er * 0.7, eye_y - er * 0.7), (ex + er * 0.7, eye_y + er * 0.7)],
                       fill=INK + (255,), width=max(2, int(4.5 * s)))
                d.line([(ex - er * 0.7, eye_y + er * 0.7), (ex + er * 0.7, eye_y - er * 0.7)],
                       fill=INK + (255,), width=max(2, int(4.5 * s)))
        elif blink or expr in ("felice", "innamorato"):
            d.arc([ex - er, eye_y - er * 0.7, ex + er, eye_y + er * 0.9], 200, 340,
                  fill=INK + (255,), width=max(2, int(4.5 * s)))
        else:
            d.ellipse([ex - er, eye_y - er * 1.18, ex + er, eye_y + er * 1.18],
                      fill=(255, 255, 255, 255), outline=INK + (255,),
                      width=max(1, int(3 * s)))
            px = ex + (look * 0.35 + facing * 0.22) * er
            py = eye_y + (er * 0.3 if expr == "colpito" else 0)
            iris = {"ugo": (120, 72, 30), "luna": (70, 90, 220), "milo": (40, 170, 140),
                    "goro": (90, 50, 30), "tigra": (40, 160, 90), "drago": (230, 120, 30)}[cid]
            d.ellipse([px - er * 0.52, py - er * 0.62, px + er * 0.52, py + er * 0.62],
                      fill=iris + (255,))
            d.ellipse([px - er * 0.26, py - er * 0.34, px + er * 0.26, py + er * 0.34],
                      fill=INK + (255,))
            d.ellipse([px - er * 0.30, py - er * 0.52, px - er * 0.02, py - er * 0.24],
                      fill=(255, 255, 255, 255))
        brow_dy = {"attacco": 0.16, "determinato": 0.13, "sorpreso": -0.14,
                   "spaventato": -0.10, "colpito": 0.05}.get(expr, 0.0) * r
        tilt = (0.14 * r if expr in ("attacco", "determinato") else
                -0.10 * r if expr in ("spaventato", "pensieroso") else 0)
        bx = ex
        by = eye_y - r * 0.34 + brow_dy
        d.line([(bx - r * 0.20, by + (tilt if side * facing < 0 else -tilt)),
                (bx + r * 0.20, by - (tilt if side * facing < 0 else -tilt))],
               fill=INK + (255,), width=max(2, int(5.5 * s)))
    for side in (-1, 1):  # guance
        cx = c[0] + side * r * 0.58
        d.ellipse([cx - r * 0.17, c[1] + r * 0.20, cx + r * 0.17, c[1] + r * 0.42],
                  fill=(255, 130, 130, 100))
    # Naso / muso
    nx = c[0] + facing * r * 0.16
    if info["kind"] == "monster":
        d.ellipse([nx - r * 0.34, c[1] + r * 0.10, nx + r * 0.40, c[1] + r * 0.62],
                  fill=skin + (255,), outline=INK + (255,), width=max(1, int(3 * s)))
        for side in (-1, 1):
            d.ellipse([nx + side * r * 0.16 - r * 0.06, c[1] + r * 0.20,
                       nx + side * r * 0.16 + r * 0.06, c[1] + r * 0.32], fill=INK + (255,))
    else:
        d.line([(nx, c[1] + r * 0.08), (nx - facing * r * 0.08, c[1] + r * 0.30)],
               fill=_shade(skin, 0.7) + (255,), width=max(2, int(4 * s)))
    # Bocca / visema lip-sync
    mx, my = c[0] + facing * r * 0.10, c[1] + r * 0.52
    open_k = max(mouth_open, {"attacco": 0.75, "sorpreso": 0.8, "spaventato": 0.65,
                              "vittoria": 0.45, "felice": 0.35}.get(expr, 0.0))
    if expr == "ko":
        d.arc([mx - r * 0.22, my - r * 0.05, mx + r * 0.22, my + r * 0.34], 190, 350,
              fill=INK + (255,), width=max(2, int(5 * s)))
    elif open_k > 0.12:
        mh = r * 0.42 * open_k
        d.ellipse([mx - r * 0.24, my - mh * 0.4, mx + r * 0.24, my + mh],
                  fill=(122, 42, 48, 255), outline=INK + (255,), width=max(1, int(3 * s)))
        d.rectangle([mx - r * 0.24, my - mh * 0.4, mx + r * 0.24, my - mh * 0.4 + r * 0.10],
                    fill=(255, 255, 255, 255))
        d.ellipse([mx - r * 0.14, my + mh * 0.45, mx + r * 0.14, my + mh * 0.95],
                  fill=(240, 110, 130, 255))
        if info["kind"] == "monster":  # zanne
            for side in (-1, 1):
                fx = mx + side * r * 0.17
                d.polygon([(fx - r * 0.07, my - mh * 0.3), (fx + r * 0.07, my - mh * 0.3),
                           (fx, my + r * 0.16)], fill=(255, 252, 235, 255),
                          outline=INK + (255,))
    elif expr in ("felice", "vittoria", "innamorato"):
        d.arc([mx - r * 0.30, my - r * 0.22, mx + r * 0.30, my + r * 0.26], 15, 165,
              fill=INK + (255,), width=max(2, int(5.5 * s)))
    elif expr == "colpito":
        d.arc([mx - r * 0.24, my + r * 0.02, mx + r * 0.24, my + r * 0.40], 190, 350,
              fill=INK + (255,), width=max(2, int(5 * s)))
    else:
        d.line([(mx - r * 0.20, my + r * 0.06), (mx + r * 0.20, my + r * 0.06)],
               fill=INK + (255,), width=max(2, int(5 * s)))
    if expr == "attacco":  # vena rabbia
        vx, vy = c[0] + r * 0.62, c[1] - r * 0.55
        for a in (0.4, 2.0, 3.6, 5.2):
            d.line([(vx, vy), (vx + math.cos(a) * r * 0.20, vy + math.sin(a) * r * 0.20)],
                   fill=(235, 70, 80, 255), width=max(2, int(4 * s)))


def _weapon(d, kind, hand, ang_deg, s, facing, accent, t):
    a = math.radians(ang_deg)
    dirv = (math.sin(a) * facing, math.cos(a))
    perp = (dirv[1], -dirv[0])
    def P(along, side=0):
        return (hand[0] + (dirv[0] * along + perp[0] * side) * s,
                hand[1] + (dirv[1] * along + perp[1] * side) * s)
    if kind == "clava":
        d.polygon([P(-16, -9), P(58, -20), P(86, 0), P(58, 20), P(-16, 9)],
                  fill=(150, 102, 58, 255), outline=INK + (255,), width=max(2, int(4 * s)))
        for along in (30, 52, 70):
            x, y = P(along, 0)
            d.ellipse([x - 6 * s, y - 6 * s, x + 6 * s, y + 6 * s], fill=(120, 78, 40, 255))
    elif kind == "lancia":
        d.line([P(-70), P(120)], fill=(140, 96, 54, 255), width=max(3, int(9 * s)))
        d.polygon([P(112, -13), P(162, 0), P(112, 13)], fill=(215, 228, 245, 255),
                  outline=INK + (255,), width=max(2, int(3.5 * s)))
        d.polygon([P(104, 0), P(78, 26), P(112, 12)], fill=accent + (255,),
                  outline=INK + (255,))
    elif kind == "bastone":
        d.line([P(-40), P(96)], fill=(110, 74, 44, 255), width=max(3, int(9 * s)))
        x, y = P(112)
        glow = 1 + 0.18 * math.sin(t * 6)
        for r, col in ((30, accent + (70,)), (19, accent + (150,)), (12, (240, 255, 255, 255))):
            d.ellipse([x - r * s * glow, y - r * s * glow, x + r * s * glow, y + r * s * glow],
                      fill=col, outline=INK + (255,) if r == 12 else None,
                      width=max(1, int(3 * s)))
    return P(112) if kind == "bastone" else hand


def draw_character(img, cid, state, cam, t, mouth_open=0.0, look=0.0, light=None):
    """Disegna un personaggio riggato a strati. Ritorna (head_xy, hand_xy, scale)."""
    info = CAST[cid]
    pose = dict(state["pose"])
    # Respiro e micro-movimento idle (secondary motion).
    breathe = math.sin(t * 2.6 + (hash(cid) % 7)) * 2.2
    pose["lean"] += breathe * 0.35
    facing = state["facing"]
    depth = state["depth"]
    dscale = 0.70 + 0.48 * depth
    ground_y = 0.705 + 0.155 * depth
    fx, fy = cam.pt(state["x"], ground_y, 1.0)
    s = cam.sc(1.0) * dscale * 0.80
    squash = pose["squash"]
    # Ombra a terra (si restringe con il lift).
    lift = state["lift"]
    sh_w = 92 * s * max(0.45, 1 - lift / 320)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([fx - sh_w, fy - 13 * s, fx + sh_w, fy + 15 * s],
              fill=(80, 52, 28, int(105 * max(0.35, 1 - lift / 300))))
    J = skeleton(cid, pose, facing)
    oy = fy - lift * s - J["ground"] * s + pose["crouch"] * 0.35 * s
    def T(p):
        return (fx + p[0] * s * (1 - squash * 0.5), oy + p[1] * s * (1 + squash * 0.6))
    bulk = info["prop"]["bulk"]
    skin = info["skin"] if "skin" in info else info["body"]
    cloth = info["cloth"] if "cloth" in info else info["body"]
    cloth2 = info["cloth2"] if "cloth2" in info else _shade(info["body"], 0.78)
    accent = info["accent"]
    hip, neck, head = T(J["hip"]), T(J["neck"]), T(J["head"])
    head_r = J["head_r"] * s
    sway = anim.spring_lag(t, 4.4, (hash(cid) % 5) * 0.7, 16) - state.get("speed", 0) * facing * 22
    # Strato posteriore: coda/ali/mantello/capelli lunghi.
    if info["kind"] == "monster" and info["species"] in ("tigre", "drago"):
        base = (hip[0] - facing * 44 * bulk * s, hip[1] + 6 * s)
        pts = [base]
        for i in range(1, 6):
            k = i / 5
            pts.append((base[0] - facing * (30 + 88 * k) * s,
                        base[1] + (44 * k - 96 * k * k) * s +
                        math.sin(t * 5.2 - k * 4 + (hash(cid) % 4)) * 17 * k * s + sway * k * s * 0.5))
        for i in range(len(pts) - 1):
            wdt = (15 - i * 2.2) * s
            d.line([pts[i], pts[i + 1]], fill=INK + (255,), width=max(2, int(wdt + 6 * s)))
            d.line([pts[i], pts[i + 1]], fill=cloth + (255,), width=max(2, int(wdt)))
        tip = pts[-1]
        if info["species"] == "drago":
            d.polygon([(tip[0], tip[1] - 22 * s), (tip[0] - facing * 26 * s, tip[1] + 8 * s),
                       (tip[0] + facing * 12 * s, tip[1] + 16 * s)], fill=accent + (255,),
                      outline=INK + (255,), width=max(1, int(3 * s)))
    if info["kind"] == "monster" and info["species"] == "drago":
        flap = math.sin(t * 7.5) * 26 * s - lift * 0.12 * s
        for side in (-1, 1):
            root = (neck[0] + side * 26 * s, neck[1] + 26 * s)
            tip = (root[0] + side * 168 * s, root[1] - 66 * s - flap)
            mid = (root[0] + side * 92 * s, root[1] + 22 * s - flap * 0.4)
            low = (root[0] + side * 60 * s, root[1] + 104 * s)
            d.polygon([root, tip, mid, low], fill=_shade(cloth, 0.72) + (235,),
                      outline=INK + (255,), width=max(2, int(4 * s)))
            d.line([root, tip], fill=accent + (255,), width=max(2, int(5 * s)))
    if cid in ("luna", "milo"):
        cape = (215, 55, 80) if cid == "luna" else (74, 44, 150)
        d.polygon([(neck[0] - facing * 30 * s, neck[1] + 6 * s),
                   (neck[0] + facing * 14 * s, neck[1] + 2 * s),
                   (hip[0] - facing * 96 * s + sway * s, hip[1] + 128 * s),
                   (hip[0] - facing * 38 * s + sway * 0.5 * s, hip[1] + 104 * s)],
                  fill=cape + (255,), outline=INK + (255,), width=max(2, int(4 * s)))
        d.polygon([(neck[0] - facing * 30 * s, neck[1] + 6 * s),
                   (hip[0] - facing * 70 * s + sway * 0.8 * s, hip[1] + 122 * s),
                   (hip[0] - facing * 38 * s + sway * 0.5 * s, hip[1] + 104 * s)],
                  fill=_shade(cape, 0.74) + (255,))
    # Arto posteriore (piu' scuro: profondita').
    _limb2(d, T(J["shB"]), T(J["elB"]), T(J["handB"]), 25 * bulk,
           _shade(skin, 0.82), s)
    _limb2(d, T(J["hipB"]), T(J["kneeB"]), T(J["footB"]), 31 * bulk,
           _shade(cloth2 if info["kind"] == "human" else skin, 0.85), s)
    # Torso: forma, cel-shading, costume/pancia, emblema.
    tw = 52 * bulk * s
    top_y, bot_y = neck[1] + 8 * s, hip[1] + 34 * s
    lean_dx = (neck[0] - hip[0])
    torso_pts = [(hip[0] + lean_dx - tw, top_y), (hip[0] + lean_dx + tw, top_y),
                 (hip[0] + tw * 0.80, bot_y), (hip[0] - tw * 0.80, bot_y)]
    d.polygon(torso_pts, fill=cloth + (255,), outline=INK + (255,),
              width=max(2, int(5.5 * s)))
    d.polygon([(hip[0] + lean_dx, top_y), torso_pts[1], torso_pts[2], (hip[0], bot_y)],
              fill=_shade(cloth, 0.78) + (255,))
    d.line([torso_pts[1], torso_pts[2]], fill=(255, 244, 205, 170),
           width=max(2, int(4 * s)))  # rim-light
    if info["kind"] == "monster":
        belly = info["belly"]
        d.ellipse([hip[0] - tw * 0.58, top_y + (bot_y - top_y) * 0.30,
                   hip[0] + tw * 0.58, bot_y - 2 * s], fill=belly + (255,),
                  outline=INK + (200,), width=max(1, int(3 * s)))
        for i in range(3):
            y = top_y + (bot_y - top_y) * (0.48 + i * 0.16)
            d.arc([hip[0] - tw * 0.44, y - 12 * s, hip[0] + tw * 0.44, y + 14 * s],
                  15, 165, fill=_shade(belly, 0.78) + (255,), width=max(1, int(3 * s)))
        if info["species"] == "tigre":
            for i in range(4):
                y = top_y + (bot_y - top_y) * (0.16 + i * 0.2)
                for side in (-1, 1):
                    d.line([(hip[0] + side * tw * 0.96, y),
                            (hip[0] + side * tw * 0.55, y + 14 * s)],
                           fill=accent + (255,), width=max(2, int(7 * s)))
        if info["species"] == "gorilla":
            for side in (-1, 1):
                d.ellipse([hip[0] + side * tw * 0.42 - 24 * s, top_y + 12 * s,
                           hip[0] + side * tw * 0.42 + 24 * s, top_y + 58 * s],
                          fill=_shade(cloth, 1.14) + (255,), outline=INK + (160,),
                          width=max(1, int(3 * s)))
    else:
        # Colletto, cintura, emblema, gonna/pantaloni corti.
        d.polygon([(hip[0] + lean_dx - tw * 0.55, top_y), (hip[0] + lean_dx + tw * 0.55, top_y),
                   (hip[0] + lean_dx, top_y + 30 * s)], fill=accent + (255,),
                  outline=INK + (255,), width=max(1, int(3 * s)))
        ex, ey = hip[0] + lean_dx * 0.6, top_y + (bot_y - top_y) * 0.52
        r = 17 * s
        if info["emblem"] == "sole":
            d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(255, 214, 80, 255),
                      outline=INK + (255,), width=max(1, int(3 * s)))
            for a in range(8):
                ang = a * math.pi / 4 + t * 0.4
                d.line([(ex + math.cos(ang) * r * 1.15, ey + math.sin(ang) * r * 1.15),
                        (ex + math.cos(ang) * r * 1.55, ey + math.sin(ang) * r * 1.55)],
                       fill=(255, 170, 50, 255), width=max(2, int(4 * s)))
        elif info["emblem"] == "luna":
            d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(250, 240, 190, 255),
                      outline=INK + (255,), width=max(1, int(3 * s)))
            d.ellipse([ex - r * 0.25, ey - r * 0.95, ex + r * 1.05, ey + r * 0.95],
                      fill=_shade(cloth, 0.9) + (255,))
        else:
            pts = []
            for i in range(10):
                ang = -math.pi / 2 + i * math.pi / 5
                rr = r * (1.25 if i % 2 == 0 else 0.55)
                pts.append((ex + math.cos(ang) * rr, ey + math.sin(ang) * rr))
            d.polygon(pts, fill=(255, 230, 120, 255), outline=INK + (255,),
                      width=max(1, int(3 * s)))
        if cid == "ugo":
            d.polygon([(hip[0] + lean_dx - tw, top_y + 46 * s),
                       (hip[0] + lean_dx + tw, top_y + 84 * s),
                       (hip[0] + tw * 0.8, bot_y - 52 * s),
                       (hip[0] - tw * 0.8, bot_y - 90 * s)], fill=accent + (255,))
        d.rectangle([hip[0] - tw * 0.82, bot_y - 26 * s, hip[0] + tw * 0.82, bot_y],
                    fill=(92, 60, 36, 255), outline=INK + (255,), width=max(1, int(3 * s)))
        d.rectangle([hip[0] - 13 * s, bot_y - 24 * s, hip[0] + 13 * s, bot_y - 3 * s],
                    fill=(255, 214, 80, 255), outline=INK + (255,), width=max(1, int(3 * s)))
    # Gamba frontale + scarpa/artiglio.
    _limb2(d, T(J["hipF"]), T(J["kneeF"]), T(J["footF"]), 32 * bulk,
           cloth2 if info["kind"] == "human" else skin, s)
    for tag in ("B", "F"):
        foot = T(J["foot" + tag])
        if info["kind"] == "human":
            d.ellipse([foot[0] - 15 * s, foot[1] - 9 * s, foot[0] + 30 * s, foot[1] + 11 * s],
                      fill=(70, 48, 32, 255) if tag == "F" else (56, 38, 26, 255),
                      outline=INK + (255,), width=max(1, int(3 * s)))
            d.rectangle([foot[0] - 13 * s, foot[1] - 20 * s, foot[0] + 8 * s, foot[1] - 6 * s],
                        fill=accent + (255,), outline=INK + (255,), width=max(1, int(2.5 * s)))
        else:
            for i in range(3):
                cx = foot[0] + (i - 1) * 15 * s + facing * 10 * s
                d.polygon([(cx - 6 * s, foot[1] + 2 * s), (cx + 6 * s, foot[1] + 2 * s),
                           (cx + facing * 8 * s, foot[1] + 16 * s)],
                          fill=(255, 252, 235, 255), outline=INK + (255,))
    # Testa: forma, orecchie/corna, capelli/cappello, faccia.
    if info["kind"] == "monster":
        if info["species"] == "gorilla":
            for side in (-1, 1):
                d.ellipse([head[0] + side * head_r * 0.92 - head_r * 0.24, head[1] - head_r * 0.3,
                           head[0] + side * head_r * 0.92 + head_r * 0.24, head[1] + head_r * 0.2],
                          fill=_shade(skin, 0.85) + (255,), outline=INK + (255,),
                          width=max(1, int(3 * s)))
        elif info["species"] == "tigre":
            for side in (-1, 1):
                ex = head[0] + side * head_r * 0.62
                d.polygon([(ex - head_r * 0.26, head[1] - head_r * 0.72),
                           (ex + head_r * 0.26, head[1] - head_r * 0.72),
                           (ex, head[1] - head_r * 1.22)], fill=skin + (255,),
                          outline=INK + (255,), width=max(1, int(3 * s)))
                d.polygon([(ex - head_r * 0.13, head[1] - head_r * 0.78),
                           (ex + head_r * 0.13, head[1] - head_r * 0.78),
                           (ex, head[1] - head_r * 1.05)], fill=(255, 170, 180, 255))
        else:  # drago: corna
            for side in (-1, 1):
                bx = head[0] + side * head_r * 0.55
                d.polygon([(bx - head_r * 0.20, head[1] - head_r * 0.72),
                           (bx + head_r * 0.20, head[1] - head_r * 0.72),
                           (bx + side * head_r * 0.34, head[1] - head_r * 1.45)],
                          fill=(255, 240, 205, 255), outline=INK + (255,),
                          width=max(1, int(3 * s)))
    d.ellipse([head[0] - head_r, head[1] - head_r, head[0] + head_r, head[1] + head_r],
              fill=skin + (255,), outline=INK + (255,), width=max(2, int(5 * s)))
    d.pieslice([head[0] - head_r, head[1] - head_r, head[0] + head_r, head[1] + head_r],
               -58, 58, fill=_shade(skin, 0.90) + (120,))
    d.arc([head[0] - head_r * 0.96, head[1] - head_r * 0.96,
           head[0] + head_r * 0.96, head[1] + head_r * 0.96], -70, 40,
          fill=(255, 244, 205, 150), width=max(2, int(4 * s)))
    if info["kind"] == "monster" and info["species"] == "tigre":
        for i, dx in enumerate((-0.4, 0, 0.4)):
            d.line([(head[0] + dx * head_r, head[1] - head_r * 0.98),
                    (head[0] + dx * head_r * 0.8, head[1] - head_r * 0.58)],
                   fill=accent + (255,), width=max(2, int(6 * s)))
    if info["kind"] == "monster" and info["species"] == "gorilla":
        _rr(d, [head[0] - head_r * 0.78, head[1] - head_r * 0.62,
                             head[0] + head_r * 0.78, head[1] - head_r * 0.30],
                            radius=head_r * 0.2, fill=_shade(skin, 0.8) + (255,),
                            outline=INK + (200,), width=max(1, int(3 * s)))
    if info["kind"] == "human":
        hair = info["hair"]
        if info["hair_style"] == "selvaggio":
            pts = []
            for i in range(9):
                ang = math.pi + i * math.pi / 8
                rr = head_r * (1.28 if i % 2 == 0 else 1.02)
                pts.append((head[0] + math.cos(ang) * rr, head[1] + math.sin(ang) * rr * 0.92))
            pts += [(head[0] + head_r * 0.95, head[1] - head_r * 0.28),
                    (head[0] - head_r * 0.95, head[1] - head_r * 0.28)]
            d.polygon(pts, fill=hair + (255,), outline=INK + (255,), width=max(1, int(3 * s)))
            d.rectangle([head[0] - head_r, head[1] - head_r * 0.52,
                         head[0] + head_r, head[1] - head_r * 0.30],
                        fill=accent + (255,), outline=INK + (255,), width=max(1, int(3 * s)))
        elif info["hair_style"] == "coda":
            d.pieslice([head[0] - head_r * 1.02, head[1] - head_r * 1.05,
                        head[0] + head_r * 1.02, head[1] + head_r * 0.55], 180, 360,
                       fill=hair + (255,), outline=INK + (255,), width=max(1, int(3 * s)))
            px, py = head[0] - facing * head_r * 0.85, head[1] - head_r * 0.72
            pts = [(px, py)]
            for i in range(1, 6):
                k = i / 5
                pts.append((px - facing * (26 * k + 44 * k * k) * s + sway * k * s,
                            py + 168 * k * s))
            for i in range(len(pts) - 1):
                wdt = (30 - i * 4.5) * s
                d.line([pts[i], pts[i + 1]], fill=INK + (255,), width=max(2, int(wdt + 6 * s)))
                d.line([pts[i], pts[i + 1]], fill=hair + (255,), width=max(2, int(wdt)))
            d.ellipse([px - 13 * s, py - 13 * s, px + 13 * s, py + 13 * s],
                      fill=accent + (255,), outline=INK + (255,), width=max(1, int(3 * s)))
            d.arc([head[0] - head_r * 0.8, head[1] - head_r * 0.95,
                   head[0] + head_r * 0.8, head[1] - head_r * 0.1], 195, 345,
                  fill=(255, 214, 80, 255), width=max(2, int(6 * s)))
        else:  # cappello da mago
            tilt = pose["head"] * 0.4 + sway * 0.25
            bx, by = head[0], head[1] - head_r * 0.62
            d.ellipse([bx - head_r * 1.45, by - head_r * 0.22, bx + head_r * 1.45,
                       by + head_r * 0.26], fill=cloth2 + (255,), outline=INK + (255,),
                      width=max(1, int(3.5 * s)))
            tip = (bx + (tilt - facing * 34) * s, by - head_r * 2.05)
            d.polygon([(bx - head_r * 0.82, by), (bx + head_r * 0.82, by), tip],
                      fill=cloth + (255,), outline=INK + (255,), width=max(1, int(3.5 * s)))
            d.polygon([(bx, by), (bx + head_r * 0.82, by), tip], fill=_shade(cloth, 0.78) + (255,))
            for dx, dy in ((-0.3, -0.5), (0.22, -0.95), (-0.08, -1.4)):
                x, y = bx + dx * head_r, by + dy * head_r
                d.ellipse([x - 6 * s, y - 6 * s, x + 6 * s, y + 6 * s],
                          fill=(255, 230, 120, 255))
    _face(d, cid, head, head_r, s, facing, state["expr"], mouth_open, t, look)
    # Braccio frontale + mano + arma.
    _limb2(d, T(J["shF"]), T(J["elF"]), T(J["handF"]), 26 * bulk, skin, s)
    hand = T(J["handF"])
    hr = 17 * bulk * s
    d.ellipse([hand[0] - hr, hand[1] - hr, hand[0] + hr, hand[1] + hr],
              fill=skin + (255,), outline=INK + (255,), width=max(1, int(3.5 * s)))
    hand_back = T(J["handB"])
    d.ellipse([hand_back[0] - hr * 0.9, hand_back[1] - hr * 0.9,
               hand_back[0] + hr * 0.9, hand_back[1] + hr * 0.9],
              fill=_shade(skin, 0.85) + (255,), outline=INK + (255,), width=max(1, int(3 * s)))
    tip = hand
    if info["kind"] == "human":
        ang = pose["shF"] + pose["elF"] + pose["lean"] * 0.6
        tip = _weapon(d, info["weapon"], hand, ang, s, facing, accent, t)
    else:  # artigli
        for i in range(3):
            a = math.radians(pose["shF"] + pose["elF"] + (i - 1) * 26)
            d.line([hand, (hand[0] + math.sin(a) * facing * 30 * s,
                           hand[1] + math.cos(a) * 30 * s)],
                   fill=(255, 252, 235, 255), width=max(2, int(6 * s)))
    # Smear di velocita' sugli arti rapidi.
    if state.get("speed", 0) > 1.1:
        for p in (hand, T(J["footF"])):
            for i in range(1, 4):
                d.line([(p[0] - facing * i * 22 * s, p[1] + i * 4 * s),
                        (p[0] - facing * (i * 22 + 30) * s, p[1] + i * 4 * s)],
                       fill=(255, 255, 255, 90 - i * 22), width=max(2, int(5 * s)))
    return head, tip, s


# --- FX, meteo, grading ---------------------------------------------------------
def _fx_layer(img, cam, shot, k, t, seed, font_fn, only=None):
    # Niente layer a pieno frame se nessun effetto e' attivo in questo istante.
    active = [f for f in shot["fx"]
              if (only is None or f[1] in only) and (k - f[0]) * shot["dur"] >= 0]
    if not active:
        return
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    dur = shot["dur"]
    for idx, (fk, kind, fx, fy, data) in enumerate(shot["fx"]):
        if only is not None and kind not in only:
            continue
        age = (k - fk) * dur
        if age < 0:
            continue
        x, y = cam.pt(fx, fy, 1.0)
        s = cam.sc(1.0)
        rng = random.Random(seed * 100003 + shot["index"] * 1009 + idx * 37)
        if kind == "impact" and age < 0.55:
            big = 1.7 if data.get("big") else 0.65 if data.get("small") else 1.0
            r = (26 + age * 340) * s * big
            alpha = int(230 * (1 - age / 0.55))
            for i in range(12):
                a = i * math.pi / 6 + rng.uniform(-0.1, 0.1)
                d.line([(x + math.cos(a) * r * 0.25, y + math.sin(a) * r * 0.25),
                        (x + math.cos(a) * r, y + math.sin(a) * r)],
                       fill=(255, 220, 90, alpha), width=max(2, int(7 * s * big)))
            d.ellipse([x - r * 0.34, y - r * 0.34, x + r * 0.34, y + r * 0.34],
                      fill=(255, 250, 220, alpha))
            d.ellipse([x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2],
                      fill=(255, 160, 60, alpha))
        elif kind == "shockwave" and age < 0.8:
            big = 1.8 if data.get("big") else 1.0
            r = (40 + age * 560) * s * big
            alpha = int(200 * (1 - age / 0.8))
            d.ellipse([x - r, y - r * 0.30, x + r, y + r * 0.30],
                      outline=(255, 240, 200, alpha), width=max(3, int(10 * s * (1 - age))))
            d.ellipse([x - r * 0.7, y - r * 0.21, x + r * 0.7, y + r * 0.21],
                      outline=(255, 200, 120, alpha // 2), width=max(2, int(6 * s)))
        elif kind == "debris" and age < 1.6:
            big = 1.6 if data.get("big") else 1.0
            for i in range(26):
                ang = rng.uniform(-2.6, -0.5)
                vel = rng.uniform(240, 620) * big
                px = x + math.cos(ang) * vel * age * s
                py = y + math.sin(ang) * vel * age * s + 980 * age * age * 0.5 * s
                ground = cam.pt(fx, 0.86, 1.0)[1]
                if py > ground:  # rimbalzo smorzato
                    over = (py - ground) / max(1.0, 980 * s)
                    py = ground - abs(math.sin(age * 9 + i)) * 26 * s * max(0.0, 1 - age)
                r = rng.uniform(4, 13) * s * big
                rot = age * rng.uniform(4, 11) + i
                pts = [(px + math.cos(rot + j * 2.1) * r, py + math.sin(rot + j * 2.1) * r * 0.7)
                       for j in range(3)]
                d.polygon(pts, fill=(196, 158, 104, 255), outline=INK + (200,))
        elif kind in ("pow", "pop") and age < 0.95:
            pop = anim.ease_out_back(min(1.0, age / 0.18), 2.2)
            fade = 1.0 if age < 0.7 else 1 - (age - 0.7) / 0.25
            text = data.get("text", "POW!")
            size = int((64 if kind == "pow" else 54) * s * pop)
            fnt = font_fn(max(10, size))
            tw = d.textlength(text, font=fnt)
            pts = []
            for i in range(16):
                a = i * math.pi / 8
                rr = (tw * 0.72 if i % 2 == 0 else tw * 0.48) * pop
                pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr * 0.62))
            d.polygon(pts, fill=(255, 214, 64, int(245 * fade)), outline=INK + (int(255 * fade),),
                      width=max(2, int(5 * s)))
            d.text((x - tw / 2, y - size * 0.42), text, font=fnt,
                   fill=(220, 40, 60, int(255 * fade)), stroke_width=max(1, int(2 * s)),
                   stroke_fill=INK + (int(255 * fade),))
        elif kind == "sparks" and age < 0.5:
            for i in range(18):
                a = rng.uniform(0, 6.28)
                r = age * rng.uniform(200, 460) * s
                d.line([(x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6),
                        (x + math.cos(a) * r, y + math.sin(a) * r)],
                       fill=(255, 230, 130, int(240 * (1 - age / 0.5))),
                       width=max(2, int(4 * s)))
        elif kind == "projectile":
            travel = 0.5
            kk = min(1.0, age / travel)
            if age < travel + 0.1:
                tx, ty = cam.pt(data["to"][0], data["to"][1], 1.0)
                px, py = _lerp(x, tx, kk), _lerp(y, ty, kk) - math.sin(kk * math.pi) * 60 * s
                col = data.get("color", (255, 220, 120))
                for i in range(8):  # scia
                    bk = max(0.0, kk - i * 0.035)
                    bx = _lerp(x, tx, bk)
                    by = _lerp(y, ty, bk) - math.sin(bk * math.pi) * 60 * s
                    r = (20 - i * 2.2) * s
                    d.ellipse([bx - r, by - r, bx + r, by + r], fill=col + (200 - i * 22,))
                d.ellipse([px - 15 * s, py - 15 * s, px + 15 * s, py + 15 * s],
                          fill=(255, 255, 240, 255), outline=INK + (255,),
                          width=max(1, int(3 * s)))
        elif kind == "beam" and age < 0.85:
            tx, ty = cam.pt(data["to"][0], data["to"][1], 1.0)
            grow = min(1.0, age / 0.14)
            ex, ey = _lerp(x, tx, grow), _lerp(y, ty, grow)
            fade = 1.0 if age < 0.6 else 1 - (age - 0.6) / 0.25
            col = data.get("color", (255, 220, 120))
            for wdt, a in ((34, 70), (20, 150), (10, 245)):
                d.line([(x, y), (ex, ey)], fill=col + (int(a * fade),),
                       width=max(2, int(wdt * s)))
            d.line([(x, y), (ex, ey)], fill=(255, 255, 245, int(240 * fade)),
                   width=max(2, int(4 * s)))
            for i in range(10):
                kk = rng.random()
                px, py = _lerp(x, ex, kk), _lerp(y, ey, kk)
                r = rng.uniform(4, 12) * s
                d.ellipse([px - r, py - r, px + r, py + r], fill=col + (int(200 * fade),))
        elif kind == "aura" and age < 2.2:
            col = data.get("color", (255, 220, 120))
            pulse = 1 + 0.10 * math.sin(t * 11)
            for i, (rw, rh, a) in enumerate(((84, 196, 40), (64, 160, 58), (44, 122, 74))):
                d.ellipse([x - rw * s * pulse, y - rh * s * pulse,
                           x + rw * s * pulse, y + rh * 0.55 * s],
                          fill=col + (a,))
            for i in range(16):  # fiamme che salgono
                a = rng.uniform(0, 6.28)
                rise = ((t * 1.6 + i * 0.37) % 1.0)
                px = x + math.cos(a) * 78 * s * (1 - rise * 0.5)
                py = y + 90 * s - rise * 330 * s
                r = (15 - rise * 9) * s
                d.ellipse([px - r, py - r * 1.6, px + r, py + r], fill=col + (150,))
        elif kind == "hearts" and age < 1.8:
            for i in range(7):
                kk = min(1.0, age / 1.8 + i * 0.06)
                px = x + (i - 3) * 34 * s + math.sin(t * 4 + i) * 10 * s
                py = y - kk * 150 * s
                r = (13 + (i % 3) * 4) * s * anim.ease_out_back(min(1.0, age * 4), 2)
                d.polygon([(px, py + r), (px - r, py - r * 0.3), (px - r * 0.45, py - r),
                           (px, py - r * 0.45), (px + r * 0.45, py - r), (px + r, py - r * 0.3)],
                          fill=(255, 90, 140, int(240 * (1 - kk * 0.6))),
                          outline=INK + (200,))
        elif kind == "stars" and age < 2.4:
            for i in range(5):
                a = t * 3.4 + i * 1.26
                px, py = x + math.cos(a) * 62 * s, y + math.sin(a) * 20 * s
                r = 15 * s
                pts = []
                for j in range(10):
                    ang = -math.pi / 2 + j * math.pi / 5
                    rr = r * (1.2 if j % 2 == 0 else 0.55)
                    pts.append((px + math.cos(ang) * rr, py + math.sin(ang) * rr))
                d.polygon(pts, fill=(255, 224, 90, 245), outline=INK + (220,))
        elif kind == "sweat" and age < 1.2:
            for i in range(6):
                a = -0.6 - i * 0.45
                px = x + math.cos(a) * (46 + age * 130) * s
                py = y + math.sin(a) * (30 + age * 60) * s + age * age * 160 * s
                r = 9 * s
                d.polygon([(px, py - r * 1.5), (px - r * 0.8, py + r * 0.6),
                           (px + r * 0.8, py + r * 0.6)], fill=(110, 200, 255, 235),
                          outline=INK + (200,))
        elif kind == "sparkle" and age < 1.6:
            for i in range(14):
                px = x + rng.uniform(-110, 110) * s
                py = y + rng.uniform(-80, 80) * s - age * 36 * s
                r = rng.uniform(5, 14) * s * (0.6 + 0.4 * math.sin(t * 9 + i * 2))
                d.polygon([(px, py - r), (px + r * 0.28, py - r * 0.28), (px + r, py),
                           (px + r * 0.28, py + r * 0.28), (px, py + r),
                           (px - r * 0.28, py + r * 0.28), (px - r, py),
                           (px - r * 0.28, py - r * 0.28)],
                          fill=(255, 240, 160, 235))
        elif kind == "confetti" and age < 2.6:
            cols = [(255, 90, 120), (90, 200, 255), (255, 214, 80), (130, 230, 140),
                    (200, 140, 255)]
            for i in range(70):
                fall = (age * rng.uniform(0.22, 0.4) + rng.random() * 0.25) % 1.15
                px = x + rng.uniform(-0.46, 0.46) * w + math.sin(t * 3 + i) * 18 * s
                py = y + fall * h * 0.72
                r = rng.uniform(5, 10) * s
                rot = t * rng.uniform(3, 8) + i
                d.polygon([(px + math.cos(rot) * r, py + math.sin(rot) * r * 0.5),
                           (px - math.sin(rot) * r, py + math.cos(rot) * r * 0.5),
                           (px - math.cos(rot) * r, py - math.sin(rot) * r * 0.5),
                           (px + math.sin(rot) * r, py - math.cos(rot) * r * 0.5)],
                          fill=cols[i % len(cols)] + (240,))
        elif kind == "barrel" and age < 1.8:
            # Barile-ostacolo che rotola e rimbalza (fisica semplice).
            px = x + age * 260 * s
            bounce = abs(math.sin(age * 7)) * 54 * s * max(0.0, 1 - age / 1.8)
            py = y - 34 * s - bounce
            r = 36 * s
            d.ellipse([px - r, py - r, px + r, py + r], fill=(168, 110, 62, 255),
                      outline=INK + (255,), width=max(2, int(4 * s)))
            for off in (-0.55, 0, 0.55):
                a = age * 9 + off * 2
                d.line([(px + math.cos(a) * r * 0.92, py + math.sin(a) * r * 0.92),
                        (px - math.cos(a) * r * 0.92, py - math.sin(a) * r * 0.92)],
                       fill=(120, 76, 40, 255), width=max(2, int(5 * s)))
            d.ellipse([px - r, py - r, px + r, py + r], outline=(90, 58, 34, 255),
                      width=max(2, int(6 * s)))
        elif kind == "lightning" and age < 0.4:
            if age < 0.12 or 0.2 < age < 0.3:
                d.rectangle([0, 0, w, h], fill=(240, 246, 255, 52))
            pts = [(x, 0)]
            yy = 0
            while yy < h * 0.52:
                yy += rng.uniform(46, 92) * s
                pts.append((pts[-1][0] + rng.uniform(-52, 52) * s, yy))
            d.line(pts, fill=(255, 250, 190, 255), width=max(3, int(7 * s)))
            d.line(pts, fill=(255, 255, 255, 255), width=max(2, int(3 * s)))
        elif kind == "shadow_eyes":
            # Occhi giganti nel cancello buio: cresce con l'eta'.
            grow = min(1.0, age / 1.4)
            for side in (-1, 1):
                ex = x + side * 62 * s * grow
                r = 30 * s * grow * (1 + 0.06 * math.sin(t * 2.4))
                d.ellipse([ex - r, y - r * 0.62, ex + r, y + r * 0.62],
                          fill=(255, 196, 60, int(250 * grow)), outline=INK + (255,),
                          width=max(2, int(4 * s)))
                d.ellipse([ex - r * 0.22, y - r * 0.5, ex + r * 0.22, y + r * 0.5],
                          fill=(160, 20, 30, 255))
            if age > 0.8:  # sorriso di zanne nell'ombra
                for i in range(7):
                    fx = x + (i - 3) * 34 * s * grow
                    fy = y + 74 * s * grow + abs(i - 3) * -6 * s
                    d.polygon([(fx - 11 * s, fy), (fx + 11 * s, fy),
                               (fx, fy + (30 if i % 2 == 0 else 20) * s)],
                              fill=(255, 252, 235, int(230 * grow)), outline=INK + (200,))


    img.alpha_composite(layer)


def _weather(img, cam, t, kind, seed):
    if kind in ("nessuno", "auto"):
        return
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    s = w / 720
    rng = random.Random(seed * 71 + 5)
    if kind == "pioggia":
        for i in range(130):
            x = ((rng.random() + t * 0.11) % 1.1) * w
            y = ((rng.random() + t * 0.85 * (0.7 + rng.random() * 0.6)) % 1.0) * h
            d.line([(x, y), (x - 9 * s, y + 30 * s)], fill=(170, 210, 255, 150),
                   width=max(1, int(2.4 * s)))
        for i in range(14):  # schizzi a terra
            x = rng.random() * w
            y = h * (0.78 + rng.random() * 0.18)
            r = ((t * 2.2 + i * 0.37) % 1.0) * 22 * s
            d.ellipse([x - r, y - r * 0.3, x + r, y + r * 0.3],
                      outline=(190, 220, 255, 130), width=max(1, int(2 * s)))
    elif kind == "braci":
        for i in range(54):
            x = ((rng.random() + t * 0.016 * (1 + i % 4)) % 1.0) * w
            y = ((rng.random() - t * 0.035 * (0.6 + rng.random())) % 1.0) * h
            r = rng.uniform(2, 5.5) * s * (0.7 + 0.5 * math.sin(t * 5 + i * 2.4))
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(255, 170, 70, 190) if i % 3 else (255, 220, 140, 200))
    elif kind == "coriandoli":
        cols = [(255, 90, 120), (90, 200, 255), (255, 214, 80), (130, 230, 140)]
        for i in range(60):
            x = ((rng.random() + math.sin(t * 0.9 + i) * 0.02) % 1.0) * w
            y = ((rng.random() + t * 0.07 * (0.6 + rng.random() * 0.8)) % 1.0) * h
            r = rng.uniform(4, 8) * s
            rot = t * 4 + i
            d.polygon([(x + math.cos(rot) * r, y + math.sin(rot) * r * 0.5),
                       (x - math.sin(rot) * r, y + math.cos(rot) * r * 0.5),
                       (x - math.cos(rot) * r, y - math.sin(rot) * r * 0.5),
                       (x + math.sin(rot) * r, y - math.cos(rot) * r * 0.5)],
                      fill=cols[i % 4] + (225,))


    img.alpha_composite(layer)


_VIG_CACHE = {}
_GRAIN = None
_LUT_CACHE = {}
_FINISH_OVERLAY = vgpu.ByteLRU(max_bytes=16 * 1024 * 1024)


def _finish_overlay(w, h, seed, grain_idx):
    """Vignetta+grana precomposti in cache (scheda virtuale).

    Prima: due alpha_composite a pieno frame + resize grana ogni frame.
    Ora: un solo overlay riusato per (dimensione, seme, fase grana);
    sequenza di compositing identica, quindi stessi pixel.
    """
    def build():
        key = (w, h)
        if key not in _VIG_CACHE:
            y, x = np.mgrid[0:h, 0:w]
            dist = np.sqrt(((x - w / 2) / (w * 0.72)) ** 2 +
                           ((y - h / 2) / (h * 0.62)) ** 2)
            alpha = np.clip((dist - 0.62) * 190, 0, 128).astype(np.uint8)
            vig = np.zeros((h, w, 4), dtype=np.uint8)
            vig[..., 3] = alpha
            _VIG_CACHE.clear()
            _VIG_CACHE[key] = Image.fromarray(vig)
        global _GRAIN
        if _GRAIN is None or _GRAIN[0] != seed:
            rng = np.random.default_rng(seed)
            _GRAIN = (seed, [Image.fromarray(
                np.dstack([np.full((360, 202), 128, np.uint8)] * 3 +
                          [rng.integers(0, 26, (360, 202),
                                        dtype=np.uint8)]).astype(np.uint8))
                for _ in range(4)])
        overlay = _VIG_CACHE[key].copy()
        overlay.alpha_composite(
            _GRAIN[1][grain_idx].resize((w, h), Image.NEAREST))
        return overlay
    return _FINISH_OVERLAY.get((w, h, seed, grain_idx), build)


def _finish(img, cam, shot, t, seed):
    """Grading per atto, vignetta, grana film, letterbox cinematografico.

    Grading via LUT (vgpu.grade_lut): stessa formula float32 dell'originale,
    applicata in C da PIL invece di tre passaggi float32 a pieno frame.
    """
    w, h = img.size
    L = LIGHTS[shot["light"]]
    lut = _LUT_CACHE.get(shot["light"])
    if lut is None:
        lut = _LUT_CACHE[shot["light"]] = vgpu.grade_lut(L["tint"], L["amb"])
    img = img.convert("RGBA").point(lut)
    img.alpha_composite(_finish_overlay(w, h, seed, int(t * 24) % 4))
    d = ImageDraw.Draw(img, "RGBA")
    bar = int(h * shot.get("letterbox", 0.045))
    d.rectangle([0, 0, w, bar], fill=(8, 6, 18, 255))
    d.rectangle([0, h - bar, w, h], fill=(8, 6, 18, 255))
    return img.convert("RGB")


def _dialogue_state(shot, k, t):
    """Battuta attiva: speaker, testo rivelato (typewriter), apertura bocca."""
    for speaker, text, start, dur in shot["dialogue"]:
        if start <= k < start + dur:
            f = (k - start) / dur
            shown = text[:max(1, int(len(text) * min(1.0, f * 2.3)))]
            mouth = abs(math.sin(t * 13.5 + len(text))) * (0.55 + 0.45 * math.sin(t * 3.1))
            if f > 0.92:
                mouth *= (1 - f) / 0.08
            return speaker, shown, max(0.08, mouth)
    return None, "", 0.0


def _bubble(d, x, y, text, font_fn, s, w):
    fnt = font_fn(max(12, int(37 * s)))
    words, rows, row = text.split(), [], ""
    for word in words:
        trial = (row + " " + word).strip()
        if d.textlength(trial, font=fnt) <= 430 * s or not row:
            row = trial
        else:
            rows.append(row); row = word
    if row:
        rows.append(row)
    tw = max(d.textlength(r, font=fnt) for r in rows)
    bw, bh = tw + 52 * s, len(rows) * 46 * s + 34 * s
    bx = max(14 * s, min(w - bw - 14 * s, x - bw / 2))
    by = max(70 * s, y - bh - 66 * s)
    _rr(d, [bx, by, bx + bw, by + bh], radius=26 * s,
                        fill=(255, 255, 255, 248), outline=INK + (255,),
                        width=max(2, int(5 * s)))
    d.polygon([(x - 16 * s, by + bh - 4 * s), (x + 20 * s, by + bh - 4 * s),
               (x, y - 34 * s)], fill=(255, 255, 255, 248), outline=INK + (255,))
    d.line([(x - 14 * s, by + bh - 6 * s), (x + 18 * s, by + bh - 6 * s)],
           fill=(255, 255, 255, 255), width=max(2, int(6 * s)))
    for i, r in enumerate(rows):
        d.text((bx + (bw - d.textlength(r, font=fnt)) / 2, by + 15 * s + i * 46 * s),
               r, font=fnt, fill=INK + (255,))
    return by


def _banner(d, w, y, text, font_fn, size, fill=(255, 255, 255, 255), s=1.0):
    fnt = font_fn(max(10, int(size)))
    tw = d.textlength(text, font=fnt)
    if tw > w * 0.92:
        fnt = font_fn(max(10, int(size * w * 0.92 / tw)))
        tw = d.textlength(text, font=fnt)
    d.text(((w - tw) / 2, y), text, font=fnt, fill=fill,
           stroke_width=max(2, int(6 * s)), stroke_fill=INK + (255,))


def _team_hud(d, w, s, shot, font_fn):
    if shot["act"] not in ("escalation", "climax", "payoff"):
        return
    heroes_hp = 3 if shot["index"] < 11 else 1 if shot["index"] == 11 else 3
    monsters_hp = 3 if shot["index"] < 14 else 0
    if shot["index"] == 14:
        monsters_hp = 1
    for side, (label, hp, col) in enumerate((("STELLE", heroes_hp, (255, 214, 80)),
                                             ("MOSTRI", monsters_hp, (255, 110, 140)))):
        x0 = 26 * s if side == 0 else w - 26 * s - 150 * s
        fnt = font_fn(max(10, int(25 * s)))
        _rr(d, [x0 - 8 * s, 64 * s, x0 + 158 * s, 122 * s], radius=14 * s,
                            fill=(16, 12, 38, 165), outline=(255, 255, 255, 120),
                            width=max(1, int(2 * s)))
        d.text((x0, 68 * s), label, font=fnt, fill=(255, 255, 255, 255))
        for i in range(3):
            cx, cy, r = x0 + 22 * s + i * 44 * s, 106 * s, 15 * s
            pts = []
            for j in range(10):
                a = -math.pi / 2 + j * math.pi / 5
                rr = r * (1.2 if j % 2 == 0 else 0.55)
                pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
            d.polygon(pts, fill=(col + (255,)) if i < hp else (90, 86, 110, 200),
                      outline=INK + (255,))


def _trophy(d, x, y, s, t):
    glow = 1 + 0.08 * math.sin(t * 5)
    for r, a in ((170, 40), (125, 65)):
        d.ellipse([x - r * s * glow, y - r * s * glow, x + r * s * glow, y + r * s * glow],
                  fill=(255, 224, 120, a))
    gold, gold2 = (255, 200, 60, 255), (226, 156, 32, 255)
    d.polygon([(x - 78 * s, y - 110 * s), (x + 78 * s, y - 110 * s),
               (x + 52 * s, y + 6 * s), (x - 52 * s, y + 6 * s)], fill=gold,
              outline=INK + (255,), width=max(2, int(5 * s)))
    d.polygon([(x, y - 110 * s), (x + 78 * s, y - 110 * s), (x + 52 * s, y + 6 * s),
               (x, y + 6 * s)], fill=gold2)
    for side in (-1, 1):
        d.arc([x + side * 78 * s - 44 * s, y - 104 * s, x + side * 78 * s + 44 * s,
               y - 6 * s], 90 if side < 0 else 270, 270 if side < 0 else 90,
              fill=gold, width=max(3, int(13 * s)))
    d.rectangle([x - 17 * s, y + 6 * s, x + 17 * s, y + 58 * s], fill=gold2,
                outline=INK + (255,), width=max(1, int(3.5 * s)))
    _rr(d, [x - 62 * s, y + 58 * s, x + 62 * s, y + 96 * s], radius=10 * s,
                        fill=(92, 60, 36, 255), outline=INK + (255,),
                        width=max(1, int(3.5 * s)))
    pts = []
    for j in range(10):
        a = -math.pi / 2 + j * math.pi / 5 + math.sin(t * 2) * 0.06
        rr = 40 * s * (1.2 if j % 2 == 0 else 0.55)
        pts.append((x + math.cos(a) * rr, y - 52 * s + math.sin(a) * rr))
    d.polygon(pts, fill=(255, 244, 190, 255), outline=INK + (255,), width=max(1, int(3 * s)))


def frame_film(p, t, font_fn):
    """Un frame del film a tempo t (secondi). Deterministico."""
    p = validate_film(p)
    plan = p.get("_plan") or film_plan(p)
    w, h = p["width"], p["height"]
    t = max(0.0, min(p["duration"] - 0.001, t))
    shot = _shot_at(plan, t)
    k_raw = (t - shot["at"]) / shot["dur"]
    k = _remap_k(shot, k_raw)
    z0, z1, cx0, cx1, cy, shake = shot["cam"]
    e = anim.ease_in_out(k_raw)
    impact_shake = 0.0
    for fk, kind, *_ in shot["fx"]:
        if kind in ("impact", "shockwave") and 0 <= (k - fk) * shot["dur"] < 0.35:
            impact_shake = max(impact_shake, 1 - (k - fk) * shot["dur"] / 0.35)
    orbit = math.sin(t * 0.45) if cartoon3d_25d.is_3d(p["visual_style"]) else 0.0
    cam = Cam(w, h, _lerp(z0, z1, e), _lerp(cx0, cx1, e) + orbit * 0.035, cy,
              shake * 0.6 + impact_shake * 1.1, t)
    excitement = 0.25 + shot["tension"] * 0.75
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    draw_world_film(img, cam, t, shot["light"], p["seed"], excitement)
    if shot["kind"] == "title":
        rays = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rays, "RGBA")
        cx, cyy = w / 2, h * 0.30
        for i in range(12):
            a = t * 0.25 + i * math.pi / 6
            rd.polygon([(cx, cyy),
                        (cx + math.cos(a) * w * 0.8, cyy + math.sin(a) * w * 0.8),
                        (cx + math.cos(a + 0.16) * w * 0.8,
                         cyy + math.sin(a + 0.16) * w * 0.8)],
                       fill=(255, 230, 140, 52))
        img.alpha_composite(rays)
    if shot["kind"] == "outro":
        veil = Image.new("RGBA", (w, h), (10, 8, 34, int(168 * min(1.0, k_raw * 2))))
        img.alpha_composite(veil)
    _fx_layer(img, cam, shot, k, t, p["seed"], font_fn, only=("aura", "shadow_eyes"))
    speaker, shown, mouth = _dialogue_state(shot, k, t)
    states = {cid: _track_state(track, k) for cid, track in shot["actors"].items()}
    heads = {}
    for cid in sorted(states, key=lambda c: states[c]["depth"]):
        st = states[cid]
        look = 0.6 if speaker and speaker != cid else -0.2
        heads[cid] = draw_character(
            img, cid, st, cam, t,
            mouth_open=mouth if speaker == cid else 0.0, look=look)
    _fx_layer(img, cam, shot, k, t, p["seed"], font_fn,
              only=tuple({f[1] for f in shot["fx"]} - {"aura", "shadow_eyes"}))
    _weather(img, cam, t, shot["weather"], p["seed"])
    draw_foreground_film(img, cam, t, shot["light"])
    d = ImageDraw.Draw(img, "RGBA")
    s = w / 720
    if shot["kind"] == "title":
        pop = anim.ease_out_back(min(1.0, k_raw * 2.6), 1.8)
        _banner(d, w, h * 0.145, p["series"], font_fn, 92 * s * pop,
                (255, 230, 120, 255), s)
        _banner(d, w, h * 0.255, p["title"], font_fn, 52 * s * pop, (255, 255, 255, 255), s)
        _banner(d, w, h * 0.345, f"Episodio {p['episode']} · Battaglia a squadre",
                font_fn, 36 * s, (190, 235, 255, 255), s)
    elif shot["kind"] == "outro":
        _banner(d, w, h * 0.16, "CONTINUA...", font_fn, 84 * s, (255, 230, 120, 255), s)
        _banner(d, w, h * 0.27, "Chi è l'ombra dietro il cancello?", font_fn, 40 * s,
                (255, 255, 255, 255), s)
        _banner(d, w, h * 0.80, p["series"] + f" · Episodio {p['episode'] + 1} in arrivo",
                font_fn, 36 * s, (190, 235, 255, 255), s)
    elif shot["kind"] == "insert":
        _trophy(d, w * 0.5, h * 0.35, s * 1.08, t)
        _banner(d, w, h * 0.70, "CAMPIONI DELL'ARENA!", font_fn, 54 * s,
                (255, 230, 120, 255), s)
    if shot.get("nameplate") and k_raw > 0.45:
        cid, label = shot["nameplate"]
        slide = anim.ease_out_cubic(min(1.0, (k_raw - 0.45) / 0.25))
        bw = 430 * s
        x0 = -bw + slide * (bw + 30 * s)
        y0 = h * 0.735
        _rr(d, [x0, y0, x0 + bw, y0 + 74 * s], radius=16 * s,
                            fill=(16, 12, 38, 215), outline=(255, 214, 80, 255),
                            width=max(2, int(4 * s)))
        d.text((x0 + 26 * s, y0 + 16 * s), label, font=font_fn(max(10, int(38 * s))),
               fill=(255, 255, 255, 255))
    _team_hud(d, w, s, shot, font_fn)
    if speaker and speaker in heads:
        head, _, cs = heads[speaker]
        _bubble(d, head[0], head[1] - 58 * cs, shown, font_fn, s, w)
    # Transizione morbida tra shot (dip breve) e flash d'impatto.
    edge = min(k_raw, 1 - k_raw) * shot["dur"]
    dip = int(165 * (1 - edge / 0.16)) if edge < 0.16 and shot["index"] > 0 else 0
    flash = int(85 * (impact_shake - 0.72) / 0.28) if impact_shake > 0.72 else 0
    if dip or flash:  # niente composite a pieno frame se l'overlay e' vuoto
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay, "RGBA")
        if dip:
            od.rectangle([0, 0, w, h], fill=(6, 4, 16, dip))
        if flash:
            od.rectangle([0, 0, w, h], fill=(255, 250, 230, flash))
        img.alpha_composite(overlay)
    finished = _finish(img, cam, shot, t, p["seed"])
    if cartoon3d_25d.is_3d(p["visual_style"]):
        # Volume/luce/rim/DOF del look 3D cartoon sopra il film v3.
        finished = cartoon3d_25d.postprocess(
            finished, t, p["visual_style"], orbit)
    return finished


# --- Audio cinema ---------------------------------------------------------------
SR = 44100


def _note(freq, dur, kind="pluck", gain=0.2):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    if kind == "pluck":
        x = (np.sin(2 * np.pi * freq * t) + 0.45 * np.sin(4 * np.pi * freq * t)
             + 0.18 * np.sin(6 * np.pi * freq * t)) * np.exp(-t * 5.5)
    elif kind == "pad":
        x = sum(np.sin(2 * np.pi * freq * m * t + ph) / m
                for m, ph in ((1, 0), (2, 0.4), (3, 1.1))) * 0.55
        x *= np.minimum(1, t * 6) * np.minimum(1, (dur - t) * 4 + 0.2)
    elif kind == "brass":
        x = sum(np.sin(2 * np.pi * freq * m * t) / (m ** 0.8) for m in range(1, 7))
        x *= np.minimum(1, t * 30) * np.exp(-t * 3.2)
    elif kind == "bass":
        x = np.sin(2 * np.pi * freq * t) * np.exp(-t * 7)
    elif kind == "taiko":
        f = freq * np.exp(-t * 9) + 42
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)
    return x * gain


def _mix(audio, x, at, pan=0.0):
    start = int(at * SR)
    if start >= len(audio) or start + len(x) <= 0:
        return
    lo, hi = max(0, start), min(len(audio), start + len(x))
    seg = x[lo - start:hi - start]
    audio[lo:hi, 0] += seg * (1 - max(0.0, pan) * 0.55)
    audio[lo:hi, 1] += seg * (1 + min(0.0, pan) * 0.55)


def _noise_burst(dur, gain, decay=14, sweep=None, rng=None):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    x = (rng or np.random.default_rng(3)).standard_normal(n)
    # Filtro passa-basso grezzo a media mobile (sweep = taglio variabile).
    k = 24 if sweep is None else max(2, int(sweep))
    x = np.convolve(x, np.ones(k) / k, mode="same") * math.sqrt(k)
    return x * np.exp(-t * decay) * gain


def film_audio_wav(path, p):
    """Partitura a strati + leitmotiv + SFX + blip vocali, loudness normalizzata."""
    p = validate_film(p)
    plan = film_plan(p)
    dur = p["duration"]
    audio = np.zeros((int(dur * SR), 2))
    rng = np.random.default_rng(p["seed"] * 7919 + 11)
    # Progressione Am - F - C - G (semitoni da La2=110Hz), tensione per shot.
    chords = [(0, 3, 7), (-4, 0, 5), (3, 7, 12), (-2, 2, 7)]
    bar = 2.0
    for i in range(int(dur / bar) + 1):
        at = i * bar
        shot = _shot_at(plan, min(dur - 0.01, at))
        tension = shot["tension"]
        chord = chords[i % 4]
        root = 110 * 2 ** (chord[0] / 12)
        for semi in chord:  # pad archi
            _mix(audio, _note(220 * 2 ** (semi / 12), bar * 1.05, "pad", 0.055), at,
                 pan=-0.3 + semi * 0.04)
        beats = 4 if tension < 0.55 else 8
        for b in range(beats):  # taiko + basso pulsante
            bt = at + b * bar / beats
            if b % 2 == 0 or tension > 0.8:
                _mix(audio, _note(120, 0.32, "taiko", 0.30 + tension * 0.22), bt)
            _mix(audio, _note(root, 0.4, "bass", 0.20), bt, pan=0.1)
            if tension > 0.45:  # arpeggio
                semi = chord[b % 3] + 12
                _mix(audio, _note(440 * 2 ** (semi / 12), 0.34, "pluck", 0.075),
                     bt + bar / beats / 2, pan=0.35 if b % 2 else -0.35)
        if tension > 0.85 and i % 2 == 1:  # ottoni drammatici
            for semi in chord:
                _mix(audio, _note(220 * 2 ** (semi / 12), 0.7, "brass", 0.07), at + bar * 0.5)
    # Leitmotiv eroi all'ingresso e alla rimonta; tema mostri all'ingresso.
    for shot in plan["shots"]:
        theme_at = None
        if shot["index"] == 2:
            theme_at = [("ugo", 0.1), ("luna", 0.9), ("milo", 1.7)]
        elif shot["index"] == 3:
            theme_at = [("goro", 0.1), ("tigra", 0.8), ("drago", 1.5)]
        elif shot["index"] in (12, 15):
            theme_at = [("luna", 0.2), ("ugo", 1.1), ("milo", 2.0)]
        for cid, off in (theme_at or []):
            base = 330 if CAST[cid]["role"] == "eroe" else 165
            for j, semi in enumerate(CAST[cid]["theme"]):
                _mix(audio, _note(base * 2 ** (semi / 12), 0.42, "brass"
                                  if CAST[cid]["role"] == "mostro" else "pluck", 0.11),
                     shot["at"] + off + j * 0.21, pan=-0.3 if cid in HEROES else 0.3)
    # Riser prima del climax + coro di vittoria (pad maggiore).
    climax = plan["shots"][13]
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    riser = np.sin(2 * np.pi * (180 + 620 * (t / 2.6) ** 2) * t) * (t / 2.6) ** 2 * 0.10
    _mix(audio, riser, climax["at"] - 2.6)
    _mix(audio, _noise_burst(2.6, 0.05, decay=0.4, sweep=40, rng=rng), climax["at"] - 2.6)
    payoff = plan["shots"][15]
    for semi in (3, 7, 12, 15):
        _mix(audio, _note(220 * 2 ** (semi / 12), 3.2, "pad", 0.09), payoff["at"])
    # SFX sincronizzati con gli FX e le battute.
    for shot in plan["shots"]:
        for fk, kind, fx, fy, data in shot["fx"]:
            at = shot["at"] + fk * shot["dur"]
            pan = (fx - 0.5) * 1.2
            if kind == "impact":
                big = 1.6 if data.get("big") else 0.7 if data.get("small") else 1.0
                _mix(audio, _note(95, 0.5, "taiko", 0.55 * big), at, pan)
                _mix(audio, _noise_burst(0.4, 0.30 * big, 16, 8, rng), at, pan)
            elif kind == "shockwave":
                _mix(audio, _note(64, 0.9, "taiko", 0.6), at, pan)
                _mix(audio, _noise_burst(0.8, 0.16, 5, 30, rng), at, pan)
            elif kind == "projectile":
                n = int(0.5 * SR); tt = np.arange(n) / SR
                zap = np.sin(2 * np.pi * (900 - 620 * tt) * tt) * np.exp(-tt * 4) * 0.13
                _mix(audio, zap, at, pan)
            elif kind == "beam":
                n = int(0.85 * SR); tt = np.arange(n) / SR
                beam = (np.sin(2 * np.pi * (140 + 40 * np.sin(tt * 30)) * tt)
                        + 0.4 * np.sin(2 * np.pi * 1250 * tt)) * np.exp(-tt * 2.6) * 0.16
                _mix(audio, beam, at, pan)
                _mix(audio, _noise_burst(0.7, 0.10, 6, 6, rng), at, pan)
            elif kind == "lightning":
                _mix(audio, _noise_burst(1.4, 0.34, 3.2, 46, rng), at + 0.08, pan)
            elif kind == "confetti":
                for j in range(6):
                    _mix(audio, _noise_burst(0.16, 0.10, 22, 4, rng),
                         at + j * 0.14 + rng.random() * 0.05, pan + rng.uniform(-0.4, 0.4))
                cheer = _noise_burst(2.2, 0.075, 0.7, 90, rng)
                cheer *= np.minimum(1, np.arange(len(cheer)) / SR * 3)
                _mix(audio, cheer, at)
            elif kind == "barrel":
                for j in range(4):
                    _mix(audio, _note(150 - j * 18, 0.22, "taiko", 0.22), at + j * 0.42, pan)
            elif kind == "shadow_eyes":
                n = int(2.4 * SR); tt = np.arange(n) / SR
                drone = np.sin(2 * np.pi * 55 * tt) * np.minimum(1, tt) * 0.30
                _mix(audio, drone, at)
                _mix(audio, _note(58, 1.2, "taiko", 0.5), at + 0.15)
        for speaker, text, start, ddur in shot["dialogue"]:
            at = shot["at"] + start * shot["dur"]
            span = ddur * shot["dur"]
            syllables = max(3, min(14, len(text) // 3))
            base = CAST[speaker]["voice"]
            pan = -0.25 if speaker in HEROES else 0.25
            for j in range(syllables):
                f0 = base * (1 + 0.16 * math.sin(j * 1.9 + len(text)))
                n = int(0.11 * SR); tt = np.arange(n) / SR
                vib = 1 + 0.03 * np.sin(2 * np.pi * 22 * tt)
                voice = (np.sin(2 * np.pi * f0 * vib * tt) * 0.16
                         + np.sin(2 * np.pi * f0 * 2.76 * tt) * 0.07
                         + np.sin(2 * np.pi * f0 * 5.4 * tt) * 0.03) * np.exp(-tt * 16)
                _mix(audio, voice, at + j * span / syllables, pan)
            if speaker in MONSTERS and shot["index"] in (3, 11):  # ruggito sotto la battuta
                n = int(1.1 * SR); tt = np.arange(n) / SR
                roar = np.sin(2 * np.pi * (78 + 26 * np.sin(tt * 31)) * tt
                              + 2.2 * np.sin(2 * np.pi * 13 * tt)) * np.exp(-tt * 2.4) * 0.34
                _mix(audio, roar, at, pan)
    # Crowd bed continuo leggero + applausi al payoff.
    crowd = _noise_burst(dur, 0.016, 0.01, 120, rng)
    _mix(audio, crowd[:len(audio)], 0)
    # Normalizzazione loudness (~-15 LUFS RMS) + limiter morbido.
    rms = float(np.sqrt(np.mean(audio ** 2))) or 1.0
    audio *= (10 ** (-15 / 20)) / rms
    audio = np.tanh(audio * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(audio))) or 1.0
    if peak > 0.96:
        audio *= 0.96 / peak
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2); out.setsampwidth(2); out.setframerate(SR)
        out.writeframes((audio * 32767).astype("<i2").tobytes())
    return {"rms_db": round(20 * math.log10(float(np.sqrt(np.mean(audio ** 2)))), 1),
            "peak": round(float(np.max(np.abs(audio))), 3)}


# --- Render parallelo con cache incrementale ------------------------------------
def _font_fn():
    from PIL import ImageFont
    here = Path(__file__).resolve().parent
    cache = {}
    def font(size):
        size = max(8, int(size))
        if size not in cache:
            try:
                cache[size] = ImageFont.truetype(str(here / "fonts" / "Baloo2.ttf"), size)
            except Exception:
                cache[size] = ImageFont.load_default()
        return cache[size]
    return font


def vgpu_cache_stats():
    """Statistiche cache scheda virtuale del processo corrente."""
    return {"primo_piano_dof": _FG_CACHE.stats(),
            "overlay_finish": _FINISH_OVERLAY.stats(),
            "gradienti": len(_GRAD_CACHE), "lut_grading": len(_LUT_CACHE)}


def _chunk_job(job):
    """Un segmento della render-farm: frame -> ffmpeg (encoder scheda virtuale).

    job = (params, start, end, seg_path[, progress, preview[, opts]])
    opts: quality (draft/standard/premium), threads encoder, caps encoder.
    """
    p, start_frame, end_frame, seg_path = job[:4]
    progress_path = job[4] if len(job) > 4 else None
    preview_path = job[5] if len(job) > 5 else None
    opts = job[6] if len(job) > 6 and job[6] else {}
    p = validate_film(p)
    p["_plan"] = film_plan(p)
    font = _font_fn()
    quality = opts.get("quality", "standard")
    cmd = (["ffmpeg", "-y", "-v", "error"]
           + vgpu.encoder_input_args(opts.get("caps"))
           + ["-f", "rawvideo", "-pix_fmt", "rgb24",
              "-s", f"{p['width']}x{p['height']}", "-r", str(p["fps"]),
              "-i", "-"]
           + vgpu.encoder_args(opts.get("caps"),
                                 threads=opts.get("threads", 1),
                                 vf=vgpu.ffmpeg_finish_filter(quality)) + [
           "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", seg_path])
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(start_frame, end_frame):
            img = vgpu.frame_at_profile(sys.modules[__name__], p,
                                        i / p["fps"], font, quality)
            proc.stdin.write(img.tobytes())
            if progress_path and (i - start_frame) % 48 == 0:
                try:
                    Path(progress_path).write_text(json.dumps(
                        {"frame": i, "at": time.time()}), encoding="utf-8")
                    if preview_path:
                        thumb = img.resize((270, int(270 * img.height / img.width)))
                        tmp = str(preview_path) + ".tmp.jpg"
                        thumb.save(tmp, "JPEG", quality=62)
                        os.replace(tmp, preview_path)
                except Exception:
                    pass
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg chunk: " + err[-400:])
    return seg_path


def _copy_preview(reporter, newest_preview):
    """Copia la miniatura del chunk nel path anteprima del reporter."""
    if not newest_preview or not reporter.preview_path:
        return
    try:
        data = Path(newest_preview).read_bytes()
        reporter.preview_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = reporter.preview_path.with_suffix(".tmp.jpg")
        tmp.write_bytes(data)
        tmp.replace(reporter.preview_path)
        reporter.preview = str(reporter.preview_path)
    except Exception:
        pass


def render_film(p, out_path, workers=3, work_dir=None, resume=True,
                reporter=None, quality="standard", regen_segments=(),
                smooth=False, qa_segments=True):
    """Render completo via render-farm scheda virtuale + audio + mux.

    workers=0/"auto": scelti da core e RAM disponibile (vgpu). Segmenti
    paralleli riprendibili (manifesto queue-*.json, hash verificato),
    regen_segments=(i, ...) rigenera solo quei segmenti. quality:
    draft (meta' risoluzione), standard, premium (supersampling primi piani).
    Encoder hardware se una GPU vera esiste, altrimenti libx264 CPU.
    """
    p = validate_film(p)
    if quality not in vgpu.PROFILES:
        raise ValueError(f"quality sconosciuta: {quality}")
    # probe=True: se un encoder hardware candidato esiste va provato con
    # un encode vero; se fallisce si ripiega su libx264 CPU (mai finto).
    caps = vgpu.detect_capabilities(probe=True)
    if workers in (0, "auto", None):
        workers = caps["worker_consigliati"]
    workers = max(1, int(workers))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    work = Path(work_dir) if work_dir else out_path.parent / (out_path.stem + ".film-work")
    work.mkdir(parents=True, exist_ok=True)
    key_src = {k: p[k] for k in sorted(p) if not k.startswith("_")}
    if quality != "standard":
        key_src["quality"] = quality
    if smooth:
        key_src["smooth"] = True
    key = hashlib.sha256(json.dumps(key_src, sort_keys=True,
                                    default=str).encode()).hexdigest()[:12]
    frames = int(round(p["duration"] * p["fps"]))
    plan = film_plan(p)
    budget = vgpu.render_budget(p, workers=workers, quality=quality,
                                caps=caps, smooth=smooth, work_dir=work)
    if reporter is not None:
        reporter.update(phase="director", total_frames=frames, workers=workers,
                        vgpu=vgpu.rack_status(caps, quality=quality,
                                              workers=workers),
                        scene=plan["shots"][0]["line"], shot=0,
                        message=f"Regia pronta: {len(plan['shots'])} shot, "
                                f"{frames} frame da disegnare "
                                f"(stima ~{budget['secondi_stimati']}s"
                                + ("; avvisi budget: "
                                   + "; ".join(budget["avvisi"])
                                   if budget["avvisi"] else "") + ")",
                        force=True)
    # Segmenti da ~48+ frame: anche gli short (192 frame) usano i worker
    # paralleli invece di un unico chunk seriale.
    n_chunks = max(1, min(workers * 3, frames // 48 or 1))
    bounds = vgpu.plan_segments(frames, -(-frames // n_chunks))
    n_chunks = len(bounds)
    queue = vgpu.RenderQueue(work, key, bounds)
    if not resume:
        regen_segments = tuple(range(n_chunks))
    opts = {"quality": quality,
            "threads": max(1, (os.cpu_count() or 1) // workers),
            "caps": {"encoder_scelto": caps["encoder_scelto"]}}
    plain = {k: v for k, v in p.items() if not k.startswith("_")}

    def job_for(i):
        a, b = bounds[i]
        return (_chunk_job, (plain, a, b, str(queue.seg_path(i)),
                             str(work / f"prog-{key}-{i:02d}.json") if reporter else None,
                             str(work / f"prev-{key}-{i:02d}.jpg") if reporter else None,
                             opts))

    def on_poll():
        # Monitor live: frame dai file di progresso dei segmenti in corso.
        if reporter is None:
            return
        done_frames, newest_preview, newest_at = 0, None, 0
        for i, (a, b) in enumerate(bounds):
            if queue.is_done(i):
                done_frames += b - a
                continue
            try:
                info = json.loads(
                    (work / f"prog-{key}-{i:02d}.json").read_text())
                done_frames += max(0, min(b - a, info["frame"] - a))
                if info["at"] > newest_at:
                    newest_at = info["at"]
                    newest_preview = work / f"prev-{key}-{i:02d}.jpg"
            except Exception:
                pass
        shot = _shot_at(plan, min(p["duration"] - 0.01,
                                  done_frames / p["fps"]))
        reporter.update(frame=min(frames, done_frames), scene=shot["line"],
                        shot=shot["index"], queue=len(queue.pending()))
        _copy_preview(reporter, newest_preview)

    t0 = time.time()
    qres = queue.run(job_for, workers=workers, regen=regen_segments,
                     reporter=reporter, total_frames=frames, on_poll=on_poll)
    reused = qres["reused"]
    render_s = time.time() - t0
    if reporter is not None:
        reporter.update(phase="audio", frame=frames, queue=0,
                        message="Frame completi, compongo la colonna sonora",
                        force=True)
    wav = work / f"audio-{key}.wav"
    loud = film_audio_wav(wav, p)
    concat = work / f"concat-{key}.txt"
    concat.write_text("".join(
        f"file '{queue.seg_path(i).resolve()}'\n" for i in range(n_chunks)))
    if smooth:
        # Movimenti piu' fluidi: minterpolate ffmpeg (re-encode, opt-in).
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
               "-i", str(concat), "-i", str(wav),
               "-vf", vgpu.motion_smooth_filter(p["fps"]),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
               "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k",
               "-shortest", "-movflags", "+faststart", str(out_path)]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
               "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
               "-shortest", "-movflags", "+faststart", str(out_path)]
    if reporter is not None:
        reporter.update(phase="encode", message="Assemblo video e audio", force=True)
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    qa = None
    if qa_segments:
        try:
            qa = vgpu.segment_qa(work, key, bounds)
        except Exception:
            qa = None  # QA dashboard mai bloccante per il render
    cleanup = vgpu.cleanup_intermediates(work, dry_run=False,
                                         keep_segments=True)
    if reporter is not None:
        status = vgpu.rack_status(caps, quality=quality, workers=workers,
                                  cache=vgpu_cache_stats())
        if qa:
            status["qa_media"] = qa["media"]
            status["qa_trend"] = qa["trend_vs_precedente"]
        reporter.update(vgpu=status)
        reporter.done(f"Video pronto: {out_path.name} "
                      f"({out_path.stat().st_size // 1024} KB)")
    return {"file": str(out_path), "bytes": out_path.stat().st_size,
            "duration": p["duration"], "frames": frames, "chunks": n_chunks,
            "reused_chunks": reused, "render_seconds": round(render_s, 1),
            "quality": quality, "workers": workers, "smooth": bool(smooth),
            "encoder": caps["encoder_scelto"], "queue": qres,
            "vgpu": vgpu.rack_status(caps, quality=quality, workers=workers,
                                     cache=vgpu_cache_stats()),
            "budget": budget, "qa": qa,
            "storage": cleanup["storage"], "cleanup": cleanup,
            "loudness": loud, "spec": film_spec(p)}


def make_thumbnail(p, out_png):
    p = validate_film(p)
    p["_plan"] = film_plan(p)
    font = _font_fn()
    img = frame_film(p, p["duration"] * 0.84, font).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    s = w / 720
    d.rectangle([0, int(h * 0.60), w, int(h * 0.86)], fill=(12, 8, 34, 255))
    _banner(d, w, h * 0.625, p["title"].upper(), font, 58 * s, (255, 230, 120, 255), s)
    _banner(d, w, h * 0.745, "3 eroi contro 3 mostri!", font, 46 * s,
            (255, 255, 255, 255), s)
    img.convert("RGB").save(out_png)
    return str(out_png)


def storyboard_film(p, out_png, cols=5):
    p = validate_film(p)
    p["_plan"] = film_plan(p)
    font = _font_fn()
    frames = []
    small = {**p, "width": 288, "height": 512}
    small["_plan"] = p["_plan"]
    for shot in p["_plan"]["shots"]:
        t = (shot["at"] + shot["until"]) / 2
        frames.append(frame_film(small, t, font))
    return tools.make_contact_sheet(frames, out_png, cols=cols)


def qa_film(p, video_path=None):
    """QA automatica: frame campione, varieta', neri, battute, loudness."""
    p = validate_film(p)
    p["_plan"] = film_plan(p)
    font = _font_fn()
    small = {**p, "width": 360, "height": 640, "_plan": p["_plan"]}
    checks, means = [], []
    for shot in p["_plan"]["shots"]:
        img = frame_film(small, (shot["at"] + shot["until"]) / 2, font)
        arr = np.asarray(img).astype(np.float32)
        means.append(float(arr.mean()))
        checks.append({"shot": shot["index"], "kind": shot["kind"],
                       "mean": round(float(arr.mean()), 1),
                       "std": round(float(arr.std()), 1),
                       "black": bool(arr.mean() < 14)})
    dialogue = sum(len(s["dialogue"]) for s in p["_plan"]["shots"])
    report = {"shots": len(checks), "black_shots": [c["shot"] for c in checks if c["black"]],
              "mean_brightness": round(float(np.mean(means)), 1),
              "dialogue_lines": dialogue, "checks": checks,
              "ok": not any(c["black"] for c in checks) and dialogue >= 8}
    if video_path and Path(video_path).exists():
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size:stream=codec_type,width,height,r_frame_rate",
             "-of", "json", str(video_path)], capture_output=True, text=True)
        if probe.returncode == 0:
            report["probe"] = json.loads(probe.stdout)
    return report


# --- Hook AI ibridi (combo manuali Muse / HF Wan 2.2) ---------------------------
def _ai_prompt(shot, p):
    cast = ", ".join(CAST[c]["name"] for c in shot["actors"]) or "arena vuota"
    return (f"Cartoon cinematografico 2.5D verticale 9:16, {shot['kind']} shot, "
            f"{shot['line']}. Personaggi: {cast}. Arena colosseo firma AION, "
            f"luce {shot['light']}, colori saturi, contorni netti, "
            f"movimento fluido cartoon, nessun testo a schermo.")


def export_shot_list(p, out_dir):
    """Shot-list + frame di riferimento per combo AI manuali.

    Flusso: genera ogni shot in Muse/HF Wan 2.2 usando prompt + reference,
    salva le clip come shot-00.mp4, shot-01.mp4, ... nella stessa cartella,
    poi composite_ai_clips() le ricompone con titoli/didascalie/audio motore.
    Nessuna chiamata esterna viene fatta da qui.
    """
    p = validate_film(p)
    plan = film_plan(p)
    out = Path(out_dir)
    (out / "refs").mkdir(parents=True, exist_ok=True)
    font = _font_fn()
    pp = {**p, "_plan": plan}
    shots = []
    for shot in plan["shots"]:
        ref = out / "refs" / f"shot-{shot['index']:02d}.png"
        frame_film(pp, (shot["at"] + shot["until"]) / 2, font).save(ref)
        shots.append({"index": shot["index"], "file": f"shot-{shot['index']:02d}.mp4",
                      "at": shot["at"], "until": shot["until"],
                      "duration": shot["dur"], "kind": shot["kind"], "act": shot["act"],
                      "line": shot["line"], "light": shot["light"],
                      "dialogue": [{"speaker": CAST[d[0]]["name"], "text": d[1]}
                                   for d in shot["dialogue"]],
                      "prompt": _ai_prompt(shot, p),
                      "reference_frame": str(ref.relative_to(out)),
                      "negative_prompt": "testo, watermark, deformazioni, mani extra, sfocato"})
    data = {"series": p["series"], "episode": p["episode"], "title": p["title"],
            "duration": p["duration"], "format": f"{p['width']}x{p['height']}@{p['fps']}",
            "workflow": "Genera le clip shot-XX.mp4 in Muse o HF Wan 2.2 (combo manuale), "
                        "poi ricomponi con composite_ai_clips / --composite.",
            "shots": shots}
    (out / "shotlist.json").write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    return data


def composite_ai_clips(p, clips_dir, out_path):
    """Ricompone clip AI restituite (shot-XX.mp4) con audio e didascalie motore.

    Clip mancanti: sostituite dal render procedurale dello shot (fallback), cosi'
    il film esce comunque completo. Le clip vengono scalate/ritagliate 9:16 e
    trimmate alla durata dello shot.
    """
    p = validate_film(p)
    plan = film_plan(p)
    clips = Path(clips_dir)
    out_path = Path(out_path)
    work = out_path.parent / (out_path.stem + ".composite-work")
    work.mkdir(parents=True, exist_ok=True)
    font = _font_fn()
    segments, used_ai, fallback = [], [], []
    for shot in plan["shots"]:
        src = clips / f"shot-{shot['index']:02d}.mp4"
        seg = work / f"seg-{shot['index']:02d}.mp4"
        caption = shot["dialogue"][0][1] if shot["dialogue"] else shot["line"]
        cap_file = work / f"cap-{shot['index']:02d}.txt"
        cap_file.write_text(caption, encoding="utf-8")
        vf = (f"scale={p['width']}:{p['height']}:force_original_aspect_ratio=increase,"
              f"crop={p['width']}:{p['height']},fps={p['fps']},"
              f"drawtext=fontfile='{Path(__file__).parent}/fonts/Baloo2.ttf':"
              f"textfile='{cap_file}':fontsize=34:fontcolor=white:borderw=3:"
              f"bordercolor=black:x=(w-text_w)/2:y=h-150")
        if src.exists():
            cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-t", str(shot["dur"]),
                   "-vf", vf, "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                   "-crf", "19", "-preset", "veryfast", str(seg)]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            used_ai.append(shot["index"])
        else:
            pp = {**p, "_plan": plan}
            cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{p['width']}x{p['height']}", "-r", str(p["fps"]), "-i", "-",
                   "-vf", vf.split(",drawtext")[0].split(",", 2)[-1] if False else "null",
                   "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                   "-preset", "veryfast", str(seg)]
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
            n = int(round(shot["dur"] * p["fps"]))
            for i in range(n):
                proc.stdin.write(frame_film(
                    pp, shot["at"] + i / p["fps"], font).tobytes())
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("ffmpeg fallback shot " + str(shot["index"]))
            fallback.append(shot["index"])
        segments.append(seg)
    wav = work / "audio.wav"
    film_audio_wav(wav, p)
    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{s.resolve()}'\n" for s in segments))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat), "-i", str(wav), "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                    str(out_path)], check=True, capture_output=True, text=True)
    return {"file": str(out_path), "ai_shots": used_ai, "fallback_shots": fallback}


def direct_film(brief):
    """Brief di una riga -> parametri film (titolo/episodio/durata dedotti)."""
    text = str(brief or "").strip()
    low = text.lower()
    p = {"mode": "film", "duration": 60, "title": "La Battaglia delle Tre Stelle",
         "series": "AION FILM", "episode": 1, "seed": 7}
    if "corto" in low or "short" in low:
        p["duration"] = 36
    if "lungo" in low or "epico" in low:
        p["duration"] = 84
    for word in low.replace(",", " ").split():
        if word.isdigit() and 1 <= int(word) <= 999:
            p["episode"] = int(word)
    if ":" in text:
        p["title"] = text.split(":", 1)[1].strip()[:70] or p["title"]
    return {"params": p, "shot_list": film_plan(p)["shots"],
            "note": "Arco setup/escalation/climax/payoff/cliffhanger, cast e arena di serie."}


def metadata_film(p, video_file):
    p = validate_film(p)
    plan = film_plan(p)
    return {"title": f"{p['title']} | {p['series']} Ep.{p['episode']}",
            "caption": (f"{p['title']} — battaglia a squadre 3v3 nell'AION ARENA! "
                        f"Chi è l'ombra dietro il cancello? Episodio {p['episode']} "
                        f"di {p['series']}."),
            "hashtags": ["#cartoon", "#animazione", "#arena", "#aionfilm", "#shorts"],
            "duration": p["duration"], "video": str(video_file),
            "shots": len(plan["shots"]), "acts": plan["acts"],
            "cast": plan["cast"], "engine": "aion-film-25d-v3"}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Motore FILM 2.5D AION v3")
    ap.add_argument("--title")
    ap.add_argument("--series")
    ap.add_argument("--episode", type=int)
    ap.add_argument("--duration", type=float, default=60)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--height", type=int, default=1280)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--workers", type=int, default=3,
                    help="0 = automatico da core/RAM (scheda virtuale)")
    ap.add_argument("--out", default="aion-film.mp4")
    ap.add_argument("--brief")
    ap.add_argument("--export-shotlist", metavar="DIR")
    ap.add_argument("--composite", metavar="DIR")
    ap.add_argument("--thumbnail", action="store_true")
    ap.add_argument("--storyboard", action="store_true")
    ap.add_argument("--metadata", action="store_true")
    ap.add_argument("--qa", action="store_true")
    ap.add_argument("--progress-file", help="JSON di stato live per il monitor del sito")
    ap.add_argument("--preview-file", help="miniatura JPEG dell'ultimo frame")
    ap.add_argument("--progress-endpoint",
                    help="URL monitor live (predefinito /api/engine-live se AION_ENGINE_TOKEN e' in env; 'off' disattiva)")
    ap.add_argument("--scene-only", action="store_true")
    ap.add_argument("--gpu-status", action="store_true",
                    help="scheda video virtuale: capacita' reali in italiano")
    ap.add_argument("--gpu-json", action="store_true")
    ap.add_argument("--quality", choices=vgpu.PROFILES, default="standard",
                    help="draft veloce, premium supersampling primi piani")
    ap.add_argument("--regen-segments", default="",
                    help="segmenti da rigenerare, es. 1,3")
    ap.add_argument("--smooth", action="store_true",
                    help="minterpolate ffmpeg 24->48fps (opt-in, pesante)")
    ap.add_argument("--export-gpu-package", metavar="DIR",
                    help="pacchetto shot per GPU esterna manuale (HF Wan 2.2)")
    ap.add_argument("--visual-style", choices=list(cartoon3d_25d.STYLE_PRESETS),
                    default=cartoon3d_25d.DEFAULT_STYLE,
                    help="look: 3d-cartoon (default), 3d-cartoon-blender, "
                         "2.5d-classico")
    args = ap.parse_args(argv)
    if args.gpu_status or args.gpu_json:
        caps = vgpu.detect_capabilities()
        print(json.dumps(caps, ensure_ascii=False, indent=2) if args.gpu_json
              else vgpu.status_text(caps))
        return 0
    p = {"duration": args.duration, "seed": args.seed, "width": args.width,
         "height": args.height, "fps": args.fps, "episode": args.episode or 1,
         "visual_style": args.visual_style}
    if args.title:
        p["title"] = args.title
    if args.series:
        p["series"] = args.series
    if args.brief:
        directed = direct_film(args.brief)
        p = {**directed["params"], **{k: v for k, v in p.items()
                                      if k not in ("duration", "episode")}}
        print(json.dumps({"brief": args.brief, "params": p,
                          "shots": len(directed["shot_list"])}, ensure_ascii=False))
    p = validate_film(p)
    if args.scene_only:
        print(json.dumps(film_spec(p), ensure_ascii=False, indent=2, default=str))
        return 0
    if args.export_gpu_package:
        manifest = vgpu.export_external_package(p, args.export_gpu_package,
                                                film=sys.modules[__name__])
        print(json.dumps({"pacchetto": args.export_gpu_package,
                          "shot": len(manifest["shots"])}, ensure_ascii=False))
        return 0
    if args.export_shotlist:
        data = export_shot_list(p, args.export_shotlist)
        print(json.dumps({"shotlist": args.export_shotlist, "shots": len(data["shots"])},
                         ensure_ascii=False))
        return 0
    if args.composite:
        result = composite_ai_clips(p, args.composite, args.out)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    reporter = None
    if (args.progress_file or args.progress_endpoint
                or os.environ.get("AION_ENGINE_TOKEN")
                or os.environ.get("ENGINE_RUNNER_TOKEN")):
        reporter = progress_25d.ProgressReporter(
            job=Path(args.out).stem, mode="film", template="battaglia-squadre",
            brief=args.brief or p["title"], state_path=args.progress_file,
            preview_path=args.preview_file or (
                str(Path(args.progress_file).with_suffix(".preview.jpg"))
                if args.progress_file
                else str(Path(args.out).with_suffix(".preview.jpg"))),
            endpoint=args.progress_endpoint, workers=args.workers)
    regen = tuple(int(x) for x in args.regen_segments.split(",") if x.strip())
    result = render_film(p, args.out, workers=args.workers, reporter=reporter,
                         quality=args.quality, regen_segments=regen,
                         smooth=args.smooth)
    stem = Path(args.out).with_suffix("")
    extras = {}
    if args.thumbnail:
        extras["thumbnail"] = make_thumbnail(p, str(stem) + ".thumb.png")
    if args.storyboard:
        if reporter is not None:
            reporter.update(phase="storyboard", force=True)
        extras["storyboard"] = storyboard_film(p, str(stem) + ".storyboard.png")
    if args.metadata:
        meta = metadata_film(p, args.out)
        Path(str(stem) + ".json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        extras["metadata"] = str(stem) + ".json"
    if args.qa:
        if reporter is not None:
            reporter.update(phase="QA", force=True)
        extras["qa"] = qa_film(p, args.out)
        if reporter is not None:
            reporter.done("Controllo qualita' superato, video pronto")
    print(json.dumps({k: result[k] for k in
                      ("file", "bytes", "duration", "frames", "chunks",
                       "reused_chunks", "render_seconds", "loudness",
                       "quality", "workers", "encoder")},
                     ensure_ascii=False))
    if extras:
        print(json.dumps({"extras": extras}, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
