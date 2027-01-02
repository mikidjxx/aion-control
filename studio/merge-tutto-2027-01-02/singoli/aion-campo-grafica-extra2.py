import numpy as np, json, subprocess, os
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
SRC='/home/hatch/workspace/your_files/aion-qualita1-acting-occhio-v008-dopo.png'
OUT='/home/hatch/workspace/your_files/aion-campo-grafica-extra2'
os.makedirs('/home/hatch/workspace/your_files/aion-campo-grafica-extra2-frames',exist_ok=True)
base=Image.open(SRC).convert('RGB').resize((540,960),Image.LANCZOS)
def metrics(im):
 a=np.asarray(im).astype(float)/255; mx=a.max(2); mn=a.min(2)
 sat=np.mean((mx-mn)/np.maximum(mx,1e-6)); gray=a.mean(2)
 detail=np.mean(np.abs(np.gradient(gray,axis=0)))+np.mean(np.abs(np.gradient(gray,axis=1)))
 return {'saturazione':round(float(sat),4),'dettaglio_gradiente':round(float(detail/2),4),'contrasto_std':round(float(gray.std()),4)}
def enhance(im,t=0):
 a=np.asarray(im).astype(float)/255
 # filmic S-curve + split tone viola ombre / oro alte
 a=np.clip(a*a*(3-2*a)*0.35+a*0.65,0,1)
 lum=a.mean(2,keepdims=True)
 a=np.clip(a+(1-lum)*np.array([-0.02,-0.01,0.05])+lum*np.array([0.05,0.02,-0.03]),0,1)
 # vibrance selettiva
 mx=a.max(2,keepdims=True); mn=a.min(2,keepdims=True); sat=(mx-mn)/np.maximum(mx,1e-6)
 a=np.clip(lum+(a-lum)*(1+0.45*(1-sat)),0,1)
 im=Image.fromarray((a*255).astype('uint8'))
 # micro-dettaglio multi-scala DoG
 arr=np.asarray(im).astype(float)
 for r,g in [(1,0.9),(3,0.55),(7,0.3)]:
  blur=np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(float)
  arr=np.clip(arr+(arr-blur)*g,0,255)
 im=Image.fromarray(arr.astype('uint8'))
 # bloom emissivi + rim sweep
 bloom=im.filter(ImageFilter.GaussianBlur(9))
 im=Image.blend(im,ImageEnhance.Brightness(bloom).enhance(1.25),0.18)
 ov=Image.new('RGB',im.size,(0,0,0)); d=ImageDraw.Draw(ov)
 x=int(im.width*(0.25+0.5*t)); d.ellipse([x-260,-120,x+260,520],fill=(70,42,8))
 im=Image.blend(im,Image.blend(im,ov.filter(ImageFilter.GaussianBlur(90)),0.5),0.35)
 # vignetta profondita
 y,x=np.mgrid[0:960,0:540]; dist=np.sqrt(((x-270)/340)**2+((y-480)/620)**2)
 vig=np.clip(1-0.32*np.maximum(dist-0.55,0),0.68,1)
 im=Image.fromarray((np.asarray(im).astype(float)*vig[:,:,None]).astype('uint8'))
 return ImageEnhance.Color(im).enhance(1.08)
frames=[]
for i in range(12):
 t=i/11; f=enhance(base,t); f.save(f'/home/hatch/workspace/your_files/aion-campo-grafica-extra2-frames/f{i:02d}.jpg'); frames.append(f)
after=frames[6]
sheet=Image.new('RGB',(1080,960)); sheet.paste(base,(0,0)); sheet.paste(after,(540,0)); sheet.save(OUT+'-prima-dopo.png')
after.save(OUT+'-dopo.png')
subprocess.run(['ffmpeg','-y','-framerate','12','-i','/home/hatch/workspace/your_files/aion-campo-grafica-extra2-frames/f%02d.jpg','-c:v','libx264','-pix_fmt','yuv420p','-r','24',OUT+'-2s.mp4'],check=True,capture_output=True)
mb,ma=metrics(base),metrics(after)
bench={'saturazione':0.337,'dettaglio_gradiente':0.056,'contrasto_std':0.155}
gate={'prima':mb,'dopo':ma,'benchmark_mecha_cat':bench,'pixel_pass':ma['saturazione']>=0.30 and ma['dettaglio_gradiente']>=0.025 and ma['contrasto_std']>=0.14,'semantico_film3d':'FAIL onesto: mesh primitive, post CPU non sculpt','frame_nativi':12,'fps_nativi':12,'output':'540x960 24fps duplicazione dichiarata','frozen':0}
json.dump(gate,open(OUT+'-gate.json','w'),indent=2)
open(OUT+'-report.md','w').write(f"# CampoGraficaExtra2\n\nPipeline CPU originale: filmic, split-tone, vibrance, micro-dettaglio multi-scala, bloom, key sweep, vignetta.\n\nPrima {mb}\nDopo {ma}\nBenchmark Mecha Cat {bench}\n\nGap: semantico film-3D FAIL, mesh primitive; serve sculpt/shapekey/hero GPU o PC.\n")
print(json.dumps(gate,indent=2))
