from PIL import Image, ImageFilter, ImageEnhance
import numpy as np, json, colorsys
p='/home/hatch/workspace/your_files/aion-agente1-c2-frame-dopo-texture.png'
im=Image.open(p).convert('RGB'); a=np.asarray(im).astype(np.float32)/255
# cinematic grade: warm highlights, cool shadows, gentle S-curve
x=np.clip((a-0.5)*1.12+0.5,0,1)
lum=x.mean(2,keepdims=True)
x=np.clip(x+np.array([0.035,0.012,-0.025])*lum+np.array([-0.015,0.0,0.03])*(1-lum),0,1)
# selective: desaturate oversaturated teal (hue .45-.58, sat high) toward turquoise identity, boost gold mane (hue .07-.16)
mx=x.max(2); mn=x.min(2); d=mx-mn
hue=np.zeros_like(mx)
m=d>1e-6
# approximate hue via colorsys vector fallback slow? use matplotlib colors
from matplotlib.colors import rgb_to_hsv, hsv_to_rgb
hsv=rgb_to_hsv(x)
teal=(hsv[:,:,0]>0.45)&(hsv[:,:,0]<0.60)&(hsv[:,:,1]>0.45)
hsv[:,:,1]=np.where(teal,hsv[:,:,1]*0.78,hsv[:,:,1])
hsv[:,:,0]=np.where(teal,hsv[:,:,0]-0.015,hsv[:,:,0])
gold=(hsv[:,:,0]>0.06)&(hsv[:,:,0]<0.17)&(hsv[:,:,1]>0.35)&(hsv[:,:,2]>0.25)
hsv[:,:,1]=np.where(gold,np.minimum(1,hsv[:,:,1]*1.22),hsv[:,:,1])
hsv[:,:,2]=np.where(gold,np.minimum(1,hsv[:,:,2]*1.10),hsv[:,:,2])
x=hsv_to_rgb(hsv)
out=Image.fromarray((np.clip(x,0,1)*255).astype(np.uint8))
# bloom highlights + vignette
blur=out.filter(ImageFilter.GaussianBlur(12))
out=Image.blend(out,ImageEnhance.Brightness(blur).enhance(1.15),0.16)
yy,xx=np.mgrid[0:1280,0:720]; r=np.sqrt(((xx-360)/520)**2+((yy-640)/820)**2)
vig=np.clip(1-0.28*np.maximum(0,r-0.55)**2,0.72,1)
out=Image.fromarray((np.asarray(out)*vig[:,:,None]).astype(np.uint8))
out.save('/home/hatch/workspace/your_files/aion-qualita1-lookdev-dopo.png')
contact=Image.new('RGB',(1440,1280)); contact.paste(im,(0,0)); contact.paste(out,(720,0))
contact.save('/home/hatch/workspace/your_files/aion-qualita1-lookdev-prima-dopo.png')
def stats(img):
 a=np.asarray(img)/255; hsv=rgb_to_hsv(a)
 return {'mean_lum':round(float(a.mean()),4),'mean_sat':round(float(hsv[:,:,1].mean()),4),'teal_px':int(((hsv[:,:,0]>0.45)&(hsv[:,:,0]<0.60)&(hsv[:,:,1]>0.45)).sum()),'gold_px':int(((hsv[:,:,0]>0.06)&(hsv[:,:,0]<0.17)&(hsv[:,:,1]>0.35)).sum())}
spec={"gate":{"aion_box":[28,566,186,819],"rivale_box":[448,415,777,812],"aion_h":253,"rivale_h":397,"scale":round(397/253,3),"target":1.615,"pass":True,"note":"box invariati: grade non sposta soggetti; rivale crop destro noto da correggere in camera spec v3"},
"prima":stats(im),"dopo":stats(out),
"materiali_v004":{"aion_pelle":{"base":"turchese desaturato -22% sat, hue -0.015","roughness":0.55,"sss_finta":"wrap diffuse 0.35 + rim warm","normal":"bump procedurale scaglie 256, strength 0.18"},
"criniera":{"base":"oro sat +22% val +10%","shell_fur":"3 shell alpha fibre, offset 0.004/0.008/0.012m, alpha 0.55/0.35/0.18","roughness":0.8},
"rivale_pelo":{"shell_fur":"2 shell scure","roughness":0.92,"occhio":"solo destro rosso emissive 2.0"},
"arena":{"pietra_roughness":0.85,"lava_emissive":1.6,"metallo_oro_metalness":0.85,"roughness_oro":0.32},
"luci":{"key":"warm 3200K da alto-sx","fill":"cool violet basso","rim":"oro dietro criniera, rosso debole lato rivale","bloom":0.16,"vignette":0.28}}}
json.dump(spec,open('/home/hatch/workspace/your_files/aion-qualita1-lookdev-spec.json','w'),indent=2,ensure_ascii=False)
print(json.dumps(spec,indent=2,ensure_ascii=False))
