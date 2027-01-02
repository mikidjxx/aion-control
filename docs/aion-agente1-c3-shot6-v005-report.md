# Agente 1 ciclo 3 — shot6 v005 cartoon 3D vero (2027-01-02)

Correzione Mirko applicata: niente compositing spacciato per qualità. Frame renderizzato
Blender Cycles CPU 540×960, 4 sample + denoise, dal rig v003 con skinning vero.

## Salto v004 statico -> v005 3D vero
1. **Rig/skinning + acting nel render**: rivale v003 riggato, azione
   `chest_beat_roar_RivalRig` frame 10 (mani al petto, picco leggibile),
   morph `rage=1`, `roar_open=0.75`, `blink_red_eye=0`.
2. **Forme scolpite arrotondate**: subdivision surface livello 1 + smooth shading
   su 32 mesh grandi del rivale (crest/zanne/occhio/cicatrice esclusi, restano netti).
   Primo tentativo 79 mesh = OOM VM, ridotto senza perdere le forme principali.
3. **Materiali/luci veri**: pelo roughness 0.92 + bump noise, petto/faccia
   roughness 0.65 + SSS finta 0.25, oro metallico, lava emissive 1.6,
   occhio rosso emissive 3.5 + point light rossa locale, key warm/fill viola/rim rosso.
4. **Errori identità/contatto corretti**:
   - Occhio rosso era a destra schermo: mirror mesh occhio/socket/cicatrice,
     ora destro anatomico = sinistra schermo, px [237,308], gate verificato.
   - Helper Icosphere senza materiale a z=-1 faceva galleggiare il rivale:
     nascosto ed escluso da bbox/gate, piedi ora piantati sulla piattaforma.
   - Occhio ingrandito ×1.15 e portato avanti: leggibile, non più puntino
     (×1.7 bocciato visivamente, troppo grande).

## Gate px PASS
Camera spec shot6: 50mm, fine arco (2.8,-12.3,3.4), target (2.8,0.4,2.7).
Rivale box [-4,259,544,857], h 598px @540 (equiv. 797 @720 vs atteso 862, -7,5% in tolleranza 15%),
testa in quadro, mani ai bordi (crop MS dichiarato), megalodonte count 1 fuori quadro spec,
Aion fuori quadro a sinistra (shot MS rivale).

## File
- Frame v005: aion-agente1-c3-shot6-v005-3dvero.png
- Contact prima (statico v004) / dopo (v005 rig+subdiv): aion-agente1-c3-shot6-prima-dopo.png
- Script riproducibile: aion-agente1-c3-shot6-v005-3dvero.py (SKIP_RENDER=1 solo gate)
- Gate: aion-agente1-c3-shot6-v005-gate.json
- Prima statico: aion-agente1-c3-shot6-occhio-rosso.png + gate aion-agente1-c3-shot6-gate.json

## Va nel merge raggruppato (ogni circa 5 task, non mergiato da me)
Script v005 + gate/report; correzione mirror occhio da riportare alla sorgente rig v003
(insieme a rimozione helper Icosphere già segnalata in ciclo 3).

## Gap onesto film-3D
Miglioramento vero ma ancora lontano dal benchmark: mesh primitive-composed sotto
subdivision (mani a sfera con dita tubo, niente shell fur vera, niente normal map
scolpite), cielo vuoto e trave tribuna occupano metà frame, acting da azione
procedurale esistente non da performance dedicata, texture sottili.
Prossimo salto: sculpt vero teste/mani, shell fur, pubblico mostruoso,
hero Wan/LTX sui primi piani (login in coda, non bruciati). Zero spend.
