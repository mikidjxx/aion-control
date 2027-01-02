"""Proof MaterialiPBR1: prima/dopo, export, video luce rotante, gate misurato."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
import materiali_pbr as mp

OUT = Path(__file__).parent

def metriche(img):
    a = img.astype(np.float64)
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.mean(np.where(mx > 0, (mx-mn)/np.maximum(mx,1e-9), 0)))
    lum = a.mean(-1)
    det = float(np.mean(np.abs(np.gradient(lum, axis=0))) +
                np.mean(np.abs(np.gradient(lum, axis=1))))/2
    con = float(lum.std())
    clip = float(np.mean(a > 0.985))
    return dict(saturazione=round(sat,4), dettaglio=round(det,4),
                contrasto=round(con,4), clipping=round(clip,4))

def main():
    prima = mp.render_lookdev(pbr=False)
    dopo = mp.render_lookdev(pbr=True)
    # prima/dopo affiancati con etichette (testo solo nella proof, non in scena)
    W, H = 360, 640
    tela = Image.new("RGB", (W*2, H))
    tela.paste(Image.fromarray((prima*255).astype(np.uint8)), (0,0))
    tela.paste(Image.fromarray((dopo*255).astype(np.uint8)), (W,0))
    d = ImageDraw.Draw(tela)
    d.rectangle([0,0,300,44], fill=(10,6,26)); d.text((14,12), "PRIMA piatto", fill=(255,220,120))
    d.rectangle([W,0,W+430,44], fill=(10,6,26)); d.text((W+14,12), "DOPO PBR GGX+coat+sheen", fill=(255,220,120))
    nomi = list(mp.PRESET)
    for i, nome in enumerate(nomi):
        r, c = divmod(i, 3)
        x, y = W+(c+0.5)*W/3, (r+0.5)*H/4 + min(W/3,H/4)*0.44
        d.text((x-70, y), nome[:22], fill=(240,235,255))
    tela.save(OUT/"prima-dopo.png")

    # export interoperabili
    (OUT/"export").mkdir(exist_ok=True)
    (OUT/"export"/"aion-materiali.gltf.json").write_text(
        json.dumps(mp.export_gltf(), indent=1), encoding="utf-8")
    (OUT/"export"/"aion-materiali.mtlx").write_text(mp.export_materialx(), encoding="utf-8")
    (OUT/"export"/"aion-materiali-three.js").write_text(mp.export_three_js(), encoding="utf-8")
    (OUT/"export"/"aion-materiali-blender.py").write_text(mp.export_blender(), encoding="utf-8")

    # video 2s luce rotante 360x640 12fps nativi -> 24 duplicazione dichiarata
    frames = []
    for i in range(24):
        f = mp.render_lookdev(luce_angolo=-0.9+1.8*i/23, pbr=True, W=270, H=480)
        frames.append((f*255).astype(np.uint8))
    motion = float(np.mean([np.abs(frames[i+1].astype(float)-frames[i]).mean()
                            for i in range(len(frames)-1)]))
    frozen = int(sum(1 for i in range(len(frames)-1)
                     if np.abs(frames[i+1].astype(float)-frames[i]).mean() < 0.05))
    proc = subprocess.run(
        ["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s","270x480","-r","12",
         "-i","-","-vf","fps=24","-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
         str(OUT/"proof-2s.mp4")],
        input=b"".join(f.tobytes() for f in frames), capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode()[-500:]

    # verifiche fisiche: roughness alta = picco speculare piu' basso/largo;
    # metallo oro riflette colorato, dielettrico no; energia BRDF limitata
    N = np.array([[[0,0,1]]], np.float32); V = N.copy()
    L = N.copy()  # picco speculare: N=V=L=H
    alb = np.array([[[1.0,0.71,0.29]]], np.float32)
    lucido = dict(mp.PRESET["dente-oro"], roughness=0.08)
    ruvido = dict(mp.PRESET["dente-oro"], roughness=0.85)
    picco_l = float(mp.brdf(lucido, N, V, L, alb).max())
    picco_r = float(mp.brdf(ruvido, N, V, L, alb).max())
    errori = {k: mp.valida(v) for k, v in mp.PRESET.items() if mp.valida(v)}
    m_prima, m_dopo = metriche(prima), metriche(dopo)
    bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
    criteri = {
        "preset_validi": not errori and len(mp.PRESET) == 12,
        "software_registrati": len(mp.SOFTWARE) >= 10,
        "export_4_formati": all((OUT/"export"/f).stat().st_size > 200 for f in
            ["aion-materiali.gltf.json","aion-materiali.mtlx",
             "aion-materiali-three.js","aion-materiali-blender.py"]),
        "roughness_fisica": picco_l > picco_r*2,
        "dettaglio_migliora": m_dopo["dettaglio"] > m_prima["dettaglio"]*1.5,
        "saturazione_benchmark": m_dopo["saturazione"] >= bench["saturazione"],
        "contrasto_benchmark": m_dopo["contrasto"] >= bench["contrasto"],
        "clipping_ok": m_dopo["clipping"] <= 0.08,
        "video_motion": motion > 0.2 and frozen == 0,
    }
    gate = dict(agente="MaterialiPBR1", pass_=all(criteri.values()), criteri=criteri,
                prima=m_prima, dopo=m_dopo, benchmark_mecha_cat=bench,
                dettaglio_vs_benchmark=round(m_dopo["dettaglio"]/bench["dettaglio"],3),
                picco_spec_rough008=round(picco_l,3), picco_spec_rough085=round(picco_r,3),
                motion=round(motion,3), frozen=frozen, errori_preset=errori,
                nota="lookdev sfere PBR, non corpi sculpt; monitor film-3D resta FAIL")
    (OUT/"gate.json").write_text(json.dumps(gate, indent=1), encoding="utf-8")
    print(json.dumps(gate, indent=1))

if __name__ == "__main__":
    main()
