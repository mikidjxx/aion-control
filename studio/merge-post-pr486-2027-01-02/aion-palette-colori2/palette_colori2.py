"""Palette colori AION 2 — sistema palette completo, originale, stdlib+numpy.
Ruoli fissi per scena: cielo_alto, cielo_basso, fondo, piattaforma, acqua,
accento, luce, ombra. Identita' personaggi NON cambia con la palette:
Aion squalo grigio-blu (via ciano), criniera/cravatta oro, smoking nero,
1 dente oro; rivale pelo scuro, petto tan, solo occhio destro rosso.
"""
import colorsys, json, math

def hx(s): return tuple(int(s[i:i+2],16) for i in (1,3,5))
def tohex(c): return '#%02X%02X%02X' % tuple(max(0,min(255,round(v))) for v in c)

# 24 palette curate a mano (nome: 8 ruoli)
_RAW = {
 'arena-notte':      ['#171233','#3B1D5E','#241447','#2E2440','#14B8C4','#FF7A1A','#FFD23F','#0B0820'],
 'arena-lava':       ['#1A0505','#4A0E06','#2B0A08','#33201C','#0E7C86','#FF4D00','#FFC400','#120303'],
 'aurora-boreale':   ['#04121F','#0B3B4D','#0A2E3A','#1C3038','#19E3B1','#7C4DFF','#B6FF5E','#020A10'],
 'tramonto-oro':     ['#2B1055','#B23A48','#5E2A4A','#3A2A3F','#1B9AAA','#FF8C42','#FFD166','#180A2E'],
 'tempesta-viola':   ['#0D0D2B','#2E2A6E','#1E1B4B','#3A3A66','#38BDF8','#A78BFA','#E0E7FF','#06061A'],
 'giorno-turchese':  ['#7DD3FC','#E0F7FA','#38BDF8','#8D6E63','#06B6D4','#F97316','#FDE68A','#1E3A5F'],
 'deserto-sole':     ['#FDE68A','#FEF3C7','#D97706','#92400E','#2DD4BF','#DC2626','#FFF7ED','#451A03'],
 'ghiaccio-artico':  ['#0F2A44','#7DD3FC','#1E4A6E','#334155','#A5F3FC','#F472B6','#FFFFFF','#081826'],
 'foresta-smeraldo': ['#052E16','#14532D','#166534','#3F2D20','#2DD4BF','#FACC15','#BBF7D0','#02120A'],
 'citta-neon':       ['#050510','#1B1035','#120A2E','#1F1F3D','#00E5FF','#FF2E88','#FFE600','#020208'],
 'caramella-pop':    ['#FF8FAB','#FFD6E8','#FF5D8F','#7C3AED','#4CC9F0','#FFD60A','#FFFFFF','#3B0764'],
 'oceano-profondo':  ['#020617','#0C2D48','#082F49','#1E293B','#22D3EE','#F59E0B','#E2E8F0','#010409'],
 'vulcano-rosso':    ['#200404','#5C0A0A','#3B0A0A','#2A1A1A','#0F766E','#FF5722','#FFEB3B','#0D0202'],
 'luna-argento':     ['#0B1026','#232946','#1B2038','#2A2F45','#7DD3FC','#C0C8E8','#F8FAFC','#05070F'],
 'sahara-notte':     ['#1E1B4B','#7C2D12','#431407','#292018','#14B8A6','#FB923C','#FDE68A','#0C0A09'],
 'giungla-viva':     ['#022C22','#065F46','#047857','#365314','#22D3EE','#F43F5E','#FDE047','#011A14'],
 'corallo-reef':     ['#083344','#0E7490','#155E75','#44403C','#2DD4BF','#FB7185','#FEF08A','#04202E'],
 'viola-oro-reale':  ['#1E0938','#4C1D95','#2E1065','#241631','#0EA5B7','#F59E0B','#FDE68A','#0D0419'],
 'rosso-nero-rage':  ['#0A0A0A','#450A0A','#1C0505','#262626','#0E7490','#EF4444','#FCA5A5','#000000'],
 'verde-acido':      ['#0A1405','#1A2E05','#14240A','#22291C','#22D3EE','#A3E635','#ECFCCB','#050A02'],
 'rosa-tramonto':    ['#312E81','#9D4EDD','#6D28D9','#3B2A4A','#22D3EE','#FF8FA3','#FFE5EC','#170B33'],
 'bronzo-antico':    ['#1C1207','#4A2C14','#2E1D0E','#4A3826','#0F766E','#D97706','#FCD34D','#0E0803'],
 'blu-elettrico':    ['#000428','#004E92','#00264D','#1E293B','#00E5FF','#FF6B35','#E0F2FE','#00020F'],
 'arcobaleno-festa': ['#3B0764','#7C3AED','#4C1D95','#312E81','#06B6D4','#F43F5E','#FDE047','#1E0538'],
}
ROLES = ['cielo_alto','cielo_basso','fondo','piattaforma','acqua','accento','luce','ombra']
PALETTES = {n: dict(zip(ROLES,[hx(c) for c in v])) for n,v in _RAW.items()}

# Identita' fissa personaggi (mai ricolorata dalle palette)
IDENTITA = {
 'aion_pelle': hx('#5E7FA6'), 'aion_pancia': hx('#DCE9F5'),
 'aion_criniera': hx('#E8A317'), 'aion_criniera_scura': hx('#B8740A'),
 'aion_smoking': hx('#10131F'), 'aion_oro': hx('#FFC400'),
 'rivale_pelo': hx('#2B2320'), 'rivale_petto': hx('#C89B72'),
 'rivale_occhio': hx('#FF1E1E'), 'denti': hx('#FFFFFF'),
}

def _hsv(c):
    r,g,b=[v/255 for v in c]; return colorsys.rgb_to_hsv(r,g,b)
def _rgb(h,s,v):
    r,g,b=colorsys.hsv_to_rgb(h%1.0,max(0,min(1,s)),max(0,min(1,v)))
    return (r*255,g*255,b*255)

HARMONIES = {'analoga':[0,.08,.16], 'complementare':[0,.5], 'triadica':[0,1/3,2/3],
             'split':[0,.42,.58], 'tetradica':[0,.25,.5,.75], 'monocroma':[0]}

def genera_varianti():
    """Varianti armoniche da ogni palette curata: ruota tinta di fondo/accento/luce."""
    out={}
    for nome,pal in PALETTES.items():
        for harm,offs in HARMONIES.items():
            for k,off in enumerate(offs):
                if off==0: continue
                q=dict(pal)
                for ruolo in ('cielo_basso','fondo','accento'):
                    h,s,v=_hsv(pal[ruolo]); q[ruolo]=_rgb(h+off,s,v)
                out[f'{nome}-{harm}{k}']=q
    return out

def lerp_palette(a,b,t):
    return {r: tuple(a[r][i]+(b[r][i]-a[r][i])*t for i in range(3)) for r in ROLES}

def valida(pal):
    """Controlli: separazione ruoli chiave, acqua!=accento, luce chiara, ombra scura."""
    def dist(x,y): return math.sqrt(sum((x[i]-y[i])**2 for i in range(3)))
    def lum(c): return .2126*c[0]+.7152*c[1]+.0722*c[2]
    return {
      'acqua_accento': dist(pal['acqua'],pal['accento'])>70,
      'luce_chiara': lum(pal['luce'])>110,
      'ombra_scura': lum(pal['ombra'])<90,
      'cielo_gradiente': dist(pal['cielo_alto'],pal['cielo_basso'])>25,
      'piattaforma_distinta': dist(pal['piattaforma'],pal['fondo'])>18,
    }

def export_json(path):
    data={n:{r:tohex(c) for r,c in p.items()} for n,p in PALETTES.items()}
    data['_identita_fissa']={k:tohex(v) for k,v in IDENTITA.items()}
    json.dump(data,open(path,'w'),indent=1,ensure_ascii=False)

def export_css(path):
    lines=[':root{']
    for n,p in PALETTES.items():
        for r,c in p.items(): lines.append(f'  --aion-{n}-{r.replace("_","-")}:{tohex(c)};')
    lines.append('}')
    open(path,'w').write('\n'.join(lines)+'\n')

if __name__=='__main__':
    var=genera_varianti()
    ok=sum(all(valida(p).values()) for p in PALETTES.values())
    print(f'curate={len(PALETTES)} varianti={len(var)} totale={len(PALETTES)+len(var)} valide={ok}/{len(PALETTES)}')
