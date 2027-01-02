# Agente 5 — ampliamento tool grafici cartoon 3D (zero spend)

Mirko: ampliamo i tool grafici. Ricerca licenze commerciali + integrazione nel motore, meccanismi originali, niente acquisti, login in coda non toccati, nessun merge.

## Stack consigliato per ambito
- **Sculpt**: Blender (GPL-3.0, output commerciale proprio) — multires/dyntopo/voxel remesh via bpy headless, gia nel motore. E il sostituto ZBrush gratuito vero.
- **Texture**: Material Maker (MIT, grafo nodi procedurale, export PBR Godot) + Krita (GPL-3.0, arte propria) per dipinto/pattern. ArmorPaint sorgente zlib commerciale ma binari ufficiali a pagamento: non comprare, compilare da sorgente sul PC o ricostruire meccanismo layer/maschere/bake.
- **Retopo/UV/repair**: Instant Meshes (BSD-3, quad automatica, non mantenuto: fallback QuadriFlow Blender), xatlas (MIT, UV unwrap/packing C++/WASM/Python), PyMeshLab (GPL-3.0, processo esterno separato per repair/decimazione).
- **Rig**: UniRig/SkinTokens (MIT dichiarato codice+pesi, verificare pesi al download) per scheletro+skinning automatici; serve GPU CUDA 8-16GB, quindi PC Mirko/hero cloud, non VM. In VM resta Rigify/manuale Blender.
- **Lookdev**: Godot (MIT, realtime toon/DOF/pass) + OpenColorIO/ACES (BSD-3) config colore unica Blender/Godot/finishing.

## Proof leggero originale
Meccanismo grafo materiale ricostruito in codice proprio (noise tileable + warp + blend lava) che genera albedo/roughness/normal 512 e sfera lookdev prima/dopo. Gate: normali unitarie, lava 15106 px, spend 0.
File: aion-agente5-tool-grafici-proof.py, -prima-dopo.png, -albedo/-roughness/-normal.png, -gate.json, -registro.json.

## Nel merge raggruppato
Registro JSON come catalogo tool grafici del motore + script proof come modulo materiali procedurali. Prossimi passi: xatlas nel pipeline UV/bake, grafo materiali con preset arena/personaggi, SkinTokens sul PC quando Mirko riprende i login.

## Gap onesto
Ricerca+proof materiale, non sculpt/rig nuovi eseguiti: il salto cartoon 3D richiede applicare sculpt Blender + retopo + UV xatlas + paint sulle mesh Aion/rivale e auto-rig su GPU. Licenze verificate da fonti pubbliche 2027-01-02; asset community singoli da verificare uno a uno.
