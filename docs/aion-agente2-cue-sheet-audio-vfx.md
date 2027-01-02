# Agente 2 — Cue sheet audio/VFX 8 shot (12s, niente voci, -14 LUFS)

Loudness misurato ffmpeg loudnorm: **-13.99 LUFS**, TP **-1.69 dBTP**.
Eventi sfalsati: morso 3350ms → ruggito 6200ms → occhio 7800ms → breach 9500ms. Sync audio/VFX delta 0ms.

| ID | Shot | t ms | dur ms | Tipo | Cue | Raccordo |
|---|---|---|---|---|---|---|
| A01 | 1 EWS establishing | 0 | 1400 | audio | ambience arena: folla mostruosa lontana, vento vulcano, acqua fossato | apertura |
| V01 | 1 EWS establishing | 200 | 1000 | vfx | braci in salita, pinna fossato emerge lenta | apertura |
| A02 | 2 WS two-shot | 1400 | 1400 | audio | percussione bassa heartbeat 2 colpi, folla trattiene fiato | match asse+eyeline |
| V02 | 2 WS two-shot | 1400 | 1400 | vfx | polvere piattaforma, heat shimmer lava bordi | match asse+eyeline |
| A03 | 3 MS morso | 2800 | 450 | audio | whoosh slancio Aion sx->dx (pre-lap sul taglio) | match on action morso |
| V03 | 3 MS morso | 2800 | 450 | vfx | speed lines arco morso, squash anticipazione | match on action morso |
| A04 | 3 MS morso | 3350 | 500 | audio | CHOMP morso gigante + crunch + sub impact 55Hz | EVENTO morso shot3 |
| V04 | 3 MS morso | 3350 | 500 | vfx | fauci chiudono, shock ring, detriti, flash singolo | EVENTO morso shot3 |
| A05 | 3 MS morso | 3850 | 350 | audio | rimbalzo detriti, rivale grugnisce (non voce) | reaction cut |
| A06 | 4 MS pubblico+fossato | 4200 | 1600 | audio | reaction pubblico: boato+applausi mostruosi, splash pinna pan dx | reaction cut |
| V05 | 4 MS pubblico+fossato | 4200 | 1600 | vfx | pinna attraversa fossato sx->dx, scia schiuma | reaction cut |
| A07 | 5 MS ruggito | 5800 | 400 | audio | silenzio tattico: ambience duck -12dB, respiro Aion | eyeline match ruggito |
| V06 | 5 MS ruggito | 5800 | 400 | vfx | criniera si carica, particelle oro convergono | eyeline match ruggito |
| A08 | 5 MS ruggito | 6200 | 1000 | audio | RUGGITO DORATO: layer animale+sub+armoniche, picco 6600ms | EVENTO ruggito shot5 |
| V07 | 5 MS ruggito | 6200 | 1000 | vfx | anelli oro espansione, glow dente oro, camera shake leggero | EVENTO ruggito shot5 |
| A09 | 6 MS occhio rosso | 7400 | 400 | audio | taglio netto su silenzio, hum elettrico basso cresce | shot/reverse-shot |
| V08 | 6 MS occhio rosso | 7400 | 400 | vfx | rivale immobile, cicatrice in ombra | shot/reverse-shot |
| A10 | 6 MS occhio rosso | 7800 | 900 | audio | OCCHIO ROSSO: ignition zap+drone crescente, picco 8300ms | EVENTO occhio shot6 |
| V09 | 6 MS occhio rosso | 7800 | 900 | vfx | occhio destro rosso si accende (sinistro mancante), glow ramp, venature | EVENTO occhio shot6 |
| A11 | 7 WS breach | 9000 | 500 | audio | acqua fossato si gonfia, sub rumble sale | match direzione breach |
| V10 | 7 WS breach | 9000 | 500 | vfx | superficie fossato si increspa, bolle | match direzione breach |
| A12 | 7 WS breach | 9500 | 1100 | audio | BREACH megalodonte unico: splash enorme+boato acqua, picco 9900ms | EVENTO breach shot7 |
| V11 | 7 WS breach | 9500 | 1100 | vfx | megalodonte salta sx->dx, spray, gocce su lente | EVENTO breach shot7 |
| A13 | 8 EWS vittoria | 10600 | 1400 | audio | ricaduta acqua, folla esplode, sting percussivo vittoria, fade out | pullback chiusura |
| V12 | 8 EWS vittoria | 10600 | 1400 | vfx | confetti braci, Aion vittorioso sx, rivale dizzy dx, pinna riposa | pullback chiusura |

## Gate coerenza
**PASS** 8/8
- ✓ cue dentro shot dichiarato: 25 cue, confini [0, 1400, 2800, 4200, 5800, 7400, 9000, 10600, 12000]
- ✓ sync audio/VFX delta 0ms sugli eventi: coppie sincronizzate 11
- ✓ eventi sfalsati mai simultanei: morso3350 ruggito6200 occhio7800 breach9500, gap min 1600ms
- ✓ niente voci: solo ambience/SFX/percussioni/sting, nessuna traccia voce
- ✓ loudness -14 LUFS ±1: misurato -13.99 LUFS integrati, guadagno applicato 0.01dB
- ✓ true peak <= -1 dBTP: TP -1.69 dBTP
- ✓ flash <=3/s: 1 flash singolo morso 3350ms, glow ruggito/occhio ramp senza strobo
- ✓ raccordi coperti: 12 tipi raccordo

## File
- Mix proof procedurale: `aion-agente2-cue-sheet-mix-12s.wav`
- Timeline senza testo: `aion-agente2-cue-sheet-timeline.png` (bande shot, giallo=audio, azzurro=VFX, linee bianche=eventi)
- Machine-readable: `aion-agente2-cue-sheet-audio-vfx.json`

## Nel merge raggruppato
Cue sheet JSON+MD+script come contratto audio/VFX del montaggio 8 shot; SFX veri sostituiscono il mix procedurale cue per cue mantenendo ms e loudness.

## Gap onesto
Mix procedurale di timing/loudness, non sound design finale; VFX descritti e sincronizzati, non renderizzati sui frame veri. Zero spend, niente YouTube.
