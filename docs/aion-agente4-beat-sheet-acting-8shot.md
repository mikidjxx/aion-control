# Agente 4 — Beat sheet acting 8 shot arena (2027-01-02)

Sincronizzato al montaggio Agente2 `aion-agente2-montaggio-8shot.json` (12s, stessi tempi/camera),
curve da q02 shapekey spec, identità da dataset ECU v2 (guard 9/9).

## Beat e picchi
| Shot | t | Beat | Picco |
|---|---|---|---|
|1|0.0-1.4|ingresso, Aion curioso / rivale impassibile|0.77s|
|2|1.4-2.8|face-off scala 1.615, determinazione sale|2.52s|
|3|2.8-4.2|morso gigante jaw=1, rivale shock brow_raise=1|3.67s|
|4|4.2-5.8|reaction, rivale dizzy 0.7, Aion fiato corto|5.0s|
|5|5.8-7.4|ruggito dorato jaw+mane+brow=1, rivale arretra|6.76s|
|6|7.4-9.0|occhio destro rivale rosso=1, Aion allarme|8.44s|
|7|9.0-10.6|breach, stupore entrambi brow_raise=1|9.8s|
|8|10.6-12.0|vittoria grin dente oro, rivale dizzy=1|11.58s|

Eventi sfalsati come da montaggio: morso 3.67 → ruggito 6.76 → occhio 8.44, mai simultanei.
Per shot 4 keyframe (start/anticipazione/picco/settle) con brow_angry_V, brow_raise, jaw,
eye_look_x, mane_flare (rivale: fur_ridge), grin, eye_red, dizzy; frame 60fps inclusi.
Blink Aion 0.7/2.1/4.9/9.4s, rivale 1.1/4.6/8.8/11.2s, mai sui picchi. Interpolazione
smoothstep, in Blender BEZIER auto-clamped come spec q02.

## Gate identità eseguito: 23/23 PASS
Asse Aion sx/rivale dx dai box montaggio, megalodonte ≤1/shot, curve in [0,1],
occhio sinistro rivale rosso sempre 0 e cicatrice, destro rosso picco shot6 =1,
esattamente 1 dente oro ogni keyframe, picchi morso/ruggito a 1, blink fuori picco,
tempi identici al montaggio, zero testo nel proof. Prima esecuzione 22/23 (picco ruggito
diluito da interpolazione), corretta la mappatura picco e rieseguito 23/23.

## File
- `aion-agente4-beat-sheet-acting-8shot.json` (curve complete + gate)
- `aion-agente4-beat-sheet-acting-8shot-contact.png` (proof picchi 8 shot, senza testo)
- `aion-agente4-beat-sheet-acting-8shot.py` (riproducibile)

## Nel merge raggruppato
JSON beat sheet come contratto acting per rig Blender/Godot + script + proof.
Nessun push/merge da Agente 4.

## Gap onesto
Curve e timing sono pronti e verificati, ma il proof è schematico 2D: non dimostra
skinning, shape key reali sul rig v002 né acting film-3D. Le curve vanno applicate
sul .blend con skinning vero e riverificate su frame renderizzati col gate px Agente2.
