"""AION AngolazioniRiprese3: grammatica camera originale.
Angolazioni/inquadrature/scenari/prospettive per cartoon 3D.
Proiezione prospettica vera 1/Z, un movimento camera per shot,
margini >=24px, soggetti 25-60% quadro, scala rivale/Aion 1.615.
Nessun codice copiato; riferimenti solo concetti generici cinematografia.
"""
import math, json
W,H=540,960
SHOTS=[
 # nome, azimut_deg, elevazione_deg, distanza_m, fov_deg, movimento, scopo
 ("wide_establishing",0,14,26,55,"push_in","scenario arena intero"),
 ("low_angle_hero",-18,-8,11,62,"dolly_avanti","Aion eroico dal basso"),
 ("ots_rivale",24,6,13,50,"arco_lento","spalla rivale verso Aion"),
 ("ecu_acting",-8,2,7.5,42,"push_in","volti acting picco"),
 ("high_angle_arena",0,38,24,58,"crane_giu","geografia fossato/megalodonte"),
 ("dutch_tensione",12,-4,12,60,"tracking_laterale","tensione morso"),
 ("pov_rivale",30,10,10,66,"push_in","soggettiva rivale"),
 ("profilo_sequenziale",-90,4,15,48,"tracking_laterale","azione laterale leggibile"),
]
def proietta(p,cam):
    # cam: az,el,dist,fov ; mondo: x destra, y su, z verso camera
    az,el,dist,fov=[math.radians(cam[0]),math.radians(cam[1]),cam[2],math.radians(cam[3])]
    cx,cy,cz=dist*math.sin(az)*math.cos(el),dist*math.sin(el)+2.2,dist*math.cos(az)*math.cos(el)
    x,y,z=p[0]-cx,p[1]-cy,p[2]-cz
    # ruota yaw -az, pitch el
    x1=x*math.cos(-az)-z*math.sin(-az); z1=x*math.sin(-az)+z*math.cos(-az)
    y2=y*math.cos(el)-z1*math.sin(el); z2=y*math.sin(el)+z1*math.cos(el)
    d=max(0.5,-z2); f=(H/2)/math.tan(fov/2)
    return (W/2+x1*f/d, H/2-y2*f/d, d, f/d)
def scala_px(altezza_m,cam,z=0):
    a=proietta((0,0,z),cam); b=proietta((0,altezza_m,z),cam)
    return abs(a[1]-b[1])
def margini_ok(boxes,m=24):
    return all(b[0]>=m and b[1]>=m and b[2]<=W-m and b[3]<=H-m for b in boxes)
if __name__=="__main__":
    print(json.dumps([{"shot":s[0],"aion_px":round(scala_px(2.6,s[1:5]),1),
      "rivale_px":round(scala_px(4.2,s[1:5]),1)} for s in SHOTS],indent=1))
