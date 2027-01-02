# ShaderAmbienti1 — shader ambientazioni dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale
numpy (CPU), nessun asset esterno; sorgenti GLSL/WGSL esportate per portare lo
stesso stack in Godot / WebGPU sul PC di Mirko.

## Stack shader (9 strati, ognuno uno shader)
1. Cielo: gradiente + aurora fbm animata + stelle + luna con alone
2. Vulcani lontani: silhouette fbm 2 strati parallasse, nebbia, lava in cresta
3. Tribune/pubblico mostruoso: 420 istanze con bob, colori smorzati
4. Fossato turchese: onde sin+noise, fresnel, speculare luna, schiuma bordo,
   esattamente 1 megalodonte (pinna che taglia l'acqua)
5. Piattaforma basalto: noise roccia, crepe lava emissive pulsanti, anello oro,
   parete estrusa prospettica
6. Torce laterali emissive con flicker
7. Nebbia fbm + god rays dal cratere
8. Braci 160 particelle, 3 strati di parallasse
9. Grade: micro-dettaglio shader per materiale (debole in cielo, pieno a terra),
   glint, tonemap filmico, vignetta

## Gate misurato (media 24 frame nativi 12fps, output 24fps duplicazione dichiarata)
- Prima (plate piatta, stessa geometria): saturazione 0,7167, dettaglio 0,0007,
  contrasto 0,0908
- Dopo: saturazione **0,6301** (benchmark Mecha Cat 0,337 PASS),
  dettaglio **0,0265** (soglia monitor 0,025 PASS, benchmark pieno 0,0562 non raggiunto),
  contrasto **0,1420** (soglia 0,14 PASS, benchmark 0,155 vicino)
- Motion medio 1,098, **0 congelati**, audio synth vento/rombo **−14,64 LUFS misurati**
- Iterazioni oneste: v1 dettaglio 0,009 FAIL → micro-dettaglio shader 0,0247
  ancora FAIL → taratura finale 0,0265 PASS. Corretto anche pubblico
  "confetti" e piattaforma piatta (parete estrusa) dopo controllo visivo.

## Gap onesto
Gate pixel PASS ma **monitor film-3D resta FAIL**: è una plate ambiente shader
2.5D senza personaggi (di proposito, per compositing), dettaglio metà
benchmark, aurora debole, pubblico a punti, niente geometria 3D vera.
Livello animazione resta 55,1/100 finché forme/acting < 85.
Prossimo: stesso stack come shader in scena Godot/WebGPU su arena GLB v004
con personaggi sculpt/strand davanti, dettaglio in scena non in grade.

Nel merge raggruppato con approvazione Mirko: `shader_ambienti1.py` +
`proof.py` + `ambiente.glsl/.wgsl` + `gate.json` + `report.md`;
PNG/MP4 fuori repo.
