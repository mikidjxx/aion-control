#!/usr/bin/env python3
"""Genera 5 workflow ComfyUI (formato API) Wan 2.2 I2V per AION arena.
Nessun run lanciato: solo file. I nomi modello vanno allineati al template
ufficiale Wan 2.2 di Comfy Cloud se differiscono (vedi GUIDA)."""
import json, os
BASE = os.path.dirname(os.path.abspath(__file__))
IDENT = ("Aion on the LEFT: humanized muscular shark-lion hero, 2.6 m tall, turquoise shark head, "
 "golden lion mane and tail, exactly one gold tooth, black battle tuxedo, gold gazelle-pattern tie. "
 "Rival on the RIGHT: original giant gorilla, 4.2 m tall, left eye missing and scarred, only the right eye glowing red, "
 "volcanic shoulder plates. Vast volcano arena, turquoise water moat separating the battle island from the monster crowd, "
 "exactly one megalodon fin circling in the moat, lava falls, moonlight plus orange lava rim light, real foreground/midground/background "
 "depth, 3D cartoon film finish, defined materials, weight, contact shadows, dust and embers at contact points. ")
NEG = ("extra protagonist, duplicate character, extra limbs, extra fingers, deformed hands, morphing face or costume, "
 "missing gold tooth, second gold tooth, missing gazelle tie, rival with two healthy eyes, two red eyes, second megalodon, "
 "extra shark fin, text, letters, numbers, logo, watermark, subtitles, flat background, random camera shake, sudden appearance, "
 "characters swapping sides, scale ratio wrong")
SHOTS = [
 dict(n=1, slug="faceoff", img="shot1-faceoff-start.png", seed=2027010201, frames=49,
      action="One action only: both crouch in anticipation facing each other, mane, fur and tie follow-through lag, crowd cheers behind the moat, the single megalodon fin circles. Slow dolly-in only, no cut."),
 dict(n=2, slug="slam-dodge", img="shot2-slam-peak.png", seed=2027010202, frames=49,
      action="Continue from this exact peak frame, do not rewind: cracks and dust spread outward from the rival knuckle contact with weight, Aion completes one parabolic dodge and lands with squash and contact shadow, tie and mane lag behind. Lateral tracking only, foreground moat occludes frame bottom, one megalodon fin passes. No cut."),
 dict(n=3, slug="golden-roar", img="shot3-golden-roar-peak.png", seed=2027010203, frames=41,
      action="Continue from this exact frame, do not restart the roar: Aion keeps feet planted and jaw open as the already-formed golden sonic rings expand outward and push the giant rival backward step by step, sparks and embers stream past camera in depth, crowd gasps, one megalodon fin keeps circling. Slow push-in only, no cut."),
 dict(n=4, slug="giant-bite", img="shot4-bite-end.png", seed=2027010204, frames=49,
      action="One action only, ending on this frame: Aion lunges once and his jaw grows giant as he bites the rival volcanic shoulder plate, sparks and stone chips burst at the contact point, the rival staggers and sits down dizzy with orbiting stars, Aion lands in a victory bounce. Lateral tracking only, no cut, stable anatomy, weight and contact on every landing."),
 dict(n=5, slug="victory-breach", img="shot4-bite-end.png", seed=2027010205, frames=49,
      action="Continue from this frame: Aion raises both arms in victory on the left, gold tooth grin, mane and tie settle with follow-through; the dizzy rival stays seated on the right; behind them the single megalodon breaches once from the moat and splashes back, crowd erupts. Slow pull-back only, no cut, exactly one megalodon."),
]
def workflow(s):
    return {
     "_aion_meta": {"shot": s["n"], "slug": s["slug"], "input_image": "inputs/"+s["img"],
        "note": "Formato API ComfyUI. Se Comfy Cloud rifiuta un nome modello/nodo, apri il template ufficiale Wan 2.2 Image-to-Video e copia prompt, seed e parametri da GUIDA-COMFY-IT.md: NON bruciare un run per provare."},
     "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
     "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
     "3": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
     "4": {"class_type": "LoadImage", "inputs": {"image": s["img"]}},
     "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": IDENT + s["action"]}},
     "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEG}},
     "7": {"class_type": "WanImageToVideo", "inputs": {"positive": ["5", 0], "negative": ["6", 0], "vae": ["3", 0],
            "width": 576, "height": 1024, "length": s["frames"], "batch_size": 1, "start_image": ["4", 0]}},
     "8": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["7", 0], "negative": ["7", 1],
            "latent_image": ["7", 2], "seed": s["seed"], "steps": 24, "cfg": 4.0,
            "sampler_name": "uni_pc", "scheduler": "simple", "denoise": 1.0}},
     "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
     "10": {"class_type": "CreateVideo", "inputs": {"images": ["9", 0], "fps": 16.0}},
     "11": {"class_type": "SaveVideo", "inputs": {"video": ["10", 0], "filename_prefix": f"aion-comfy-shot{s['n']}-{s['slug']}", "format": "mp4", "codec": "h264"}},
    }
for s in SHOTS:
    p = os.path.join(BASE, "workflows", f"comfy-shot{s['n']}-{s['slug']}.json")
    with open(p, "w") as f: json.dump(workflow(s), f, indent=2, ensure_ascii=False)
    print(p)
