"""Palette colori AION: generazione armonie, ruoli scena, contrasto, export.
Originale, sola stdlib. Nessun asset esterno."""
import colorsys, json, math

RUOLI=["fondo","ambiente","superficie","protagonista","accento","pericolo","luce","testo"]
ARMONIE={"complementare":[0,180,30,210,150,330,45,0],
"analoga":[0,30,60,-30,90,-60,15,0],
"triadica":[0,120,240,60,180,300,30,0],
"split":[0,150,210,30,180,330,45,0],
"tetradica":[0,90,180,270,45,225,135,0],
"monocromatica":[0,8,-8,16,-16,24,-24,0],
"caldo_freddo":[210,30,200,45,190,10,55,220],
"neon_notte":[265,190,285,45,160,350,55,260]}
MOOD={"notte":(0.72,0.34),"giorno":(0.62,0.58),"tramonto":(0.78,0.46),
"tempesta":(0.38,0.36),"fiesta":(0.92,0.55),"horror":(0.55,0.24)}

def hsl_rgb(h,s,l):
    r,g,b=colorsys.hls_to_rgb((h%360)/360,max(0,min(1,l)),max(0,min(1,s)))
    return tuple(round(x*255) for x in (r,g,b))
def hexcol(c): return "#%02X%02X%02X"%c
def luminanza(c):
    def f(v):
        v/=255; return v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4
    r,g,b=map(f,c); return 0.2126*r+0.7152*g+0.0722*b
def contrasto(a,b):
    x,y=sorted((luminanza(a),luminanza(b)),reverse=True); return (x+0.05)/(y+0.05)

def genera_palette(hue_base,armonia,mood):
    sat,light=MOOD[mood]; offs=ARMONIE[armonia]
    # luminosita per ruolo: fondo scuro, luce/testo chiari -> contrasto leggibile
    Ls=[light*0.35,light*0.75,light,light*1.05,light*1.25,light*1.1,0.82,0.94]
    Ss=[sat*0.8,sat,sat*0.9,sat,sat*1.05,sat*1.1,sat*0.55,0.12]
    colori={}
    for ruolo,off,L,S in zip(RUOLI,offs,Ls,Ss):
        colori[ruolo]=hsl_rgb(hue_base+off,min(1,S),min(0.96,L))
    return {"hue":hue_base,"armonia":armonia,"mood":mood,
            "colori":{k:hexcol(v) for k,v in colori.items()},
            "contrasto_testo_fondo":round(contrasto(colori["testo"],colori["fondo"]),2),
            "contrasto_accento_fondo":round(contrasto(colori["accento"],colori["fondo"]),2)}

def catalogo():
    out=[]
    for hue in range(0,360,15):
        for arm in ARMONIE:
            for mood in MOOD:
                out.append(genera_palette(hue,arm,mood))
    return out

# Palette canoniche AION (identita: viola notte, oro, turchese, lava)
CANONICHE={
 "arena_vulcano":{"fondo":"#160A2E","ambiente":"#3B1D6E","superficie":"#2A2A3A",
  "protagonista":"#4A7FA5","accento":"#F5B921","pericolo":"#E63B1F","luce":"#FFE9A8","testo":"#FFF6E0"},
 "orbit_pianeta":{"fondo":"#0B1030","ambiente":"#1D4E89","superficie":"#7FD1C0",
  "protagonista":"#F2F2F2","accento":"#FFD23F","pericolo":"#FF5D5D","luce":"#CFF6FF","testo":"#FFFFFF"},
 "racing_giorno":{"fondo":"#87CEEB","ambiente":"#3FA34D","superficie":"#5A5A5A",
  "protagonista":"#FF8C42","accento":"#FFD23F","pericolo":"#D7263D","luce":"#FFF3B0","testo":"#14213D"},
 "horror_ombra":{"fondo":"#0A0A12","ambiente":"#1B2A4A","superficie":"#2E2E3A",
  "protagonista":"#9AA5B1","accento":"#F59E0B","pericolo":"#7F1D1D","luce":"#E5E7EB","testo":"#F9FAFB"},
 "caramella":{"fondo":"#2D1B4E","ambiente":"#FF6FA5","superficie":"#7BDFF2",
  "protagonista":"#FFF3B0","accento":"#B2F7EF","pericolo":"#EF476F","luce":"#FFFFFF","testo":"#2D1B4E"},
 "deserto_tramonto":{"fondo":"#3D1D4E","ambiente":"#C65D21","superficie":"#E8A15C",
  "protagonista":"#F4E1C1","accento":"#FFD23F","pericolo":"#9D0208","luce":"#FFE8C2","testo":"#FFF8E7"}}

def esporta_css(palette,nome="aion"):
    righe=[f":root /* {nome} */ {{"]
    for k,v in palette.items(): righe.append(f"  --{nome}-{k}: {v};")
    righe.append("}"); return "\n".join(righe)
