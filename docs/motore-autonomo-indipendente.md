# Motore indipendente autonomo — da una descrizione a un video bello e dinamico

Richiesta Mirko (2026-12-31): "Devono esserci azioni in movimento,
deve essere un bel video, non una cosa ferma; aggiungi tutto ciò
che lo rende un motore indipendente autonomo."

## Gate nominato: VIDEO BELLO E DINAMICO
Nessuno short esce se e' fermo o brutto. Gate misurati, non a occhio:
- **Dinamismo**: azioni in movimento continuo, camera dinamica
  (whip pan/push/orbit/tracking/shake/speed ramp), caos fisico,
  particelle/scie/shockwave, beat-cutting. Metriche: motion energy,
  movimento camera, cut rate, frame-diff, jerk, frozen %
  (`dynamismQA` in studio/orbit3d/envfx/motion.mjs; frozen alto o
  energia piatta = respinto e rigenerato).
- **Bellezza**: toon/cel + outline, grading/LUT, palette harmony,
  luci key/fill/rim + practicals, composition QA terzi/safe-zone
  (envfx style/lights), thumbnail leggibile a piccolo formato.

## Pipeline completa automatica (una descrizione -> video)
1. **Describe**: una frase/descrizione entra dal pannello.
2. **Plan**: direttore sceglie formato, pianeta, gag, beat 0-3/3-6/6-10s,
   max 2 protagonisti attivi, un movimento camera semplice per clip.
3. **Storyboard**: keyframe inizio/fine per clip, character sheet 3 viste,
   ambiente vuoto (ricetta di regia).
4. **Animatic**: timing chart/easing, scratch audio prima dell'animazione
   (durate misurate fissano la timeline), beat grid musicale.
5. **Assets**: generatori pianeti (Gelatina/Specchio/Bolle/Formaggio +
   nuovi da seme), gag generator, props/abitanti procedurali
   (opensimplex/shapely/svgwrite), mesh (trimesh/meshio/pygltflib).
6. **Animation**: gait/IK/spring cloth-hair, squash&stretch,
   anticipazione/overshoot, ragdoll pymunk, Godot/three.js 3D vero.
7. **Effects/lights**: envfx effects+lights+sky+terrain, meteo,
   teleport, shockwave, speed lines, colour script.
8. **Audio**: jingle pretty_midi/mido, SFX pedalboard/soundfile,
   loudnorm ffmpeg, sottotitoli pysubs2.
9. **Edit**: beat-cutting, speed ramp, whip pan tra clip, grading
   LUT/OCIO, grain/vignette/glow, motion blur.
10. **QA**: contact sheet ogni 2s, SSIM/frame-diff/optical flow,
    gate dinamismo+bellezza, rigenerazione per segmento fallito
    (self-QA loop finche' passa o budget esaurito).
11. **Thumbnail/caption**: title/thumbnail preset, caption+hashtag
    preset EN (variante IT).
12. **Library/publish-queue**: libreria video, coda pubblicazione
    (YouTube escluso finche' Mirko non collega lui; TikTok/Instagram
    via Buffer).

## Autonomia (sempre acceso, si ripara da solo)
- **Always-on queue**: coda persistente, worker che riprende dopo
  riavvio, priorita' e dedup.
- **Self-QA/regeneration**: ogni segmento rigenerato da solo se
  fallisce un gate; mai bloccare l'intero episodio per una clip.
- **Series continuity**: bible di serie, registro pianeti/personaggi,
  stato episodi (cosa e' gia' successo, gag gia' usate).
- **Planet/gag generators**: nuovi pianeti e gag da seme deterministico,
  stessa arena/identita' visiva AION.
- **Tool orchestration**: rack onesto dei tool per reparti
  (docs/tool-catalogo-reparti.md, studio/tool3d_25d.py --status):
  il direttore sceglie solo tool `ready` misurati, mai dichiarati.
- **Render farm/resume**: frame deterministici per range, worker
  paralleli, ripresa da checkpoint senza rifare i frame buoni.
- **Quota/fuel**: budget zero-spesa, guardia RAM/CPU, limiti
  giornalieri rispettati, niente servizi a pagamento.
- **Truthful live monitor**: pannello che mostra solo stato vero
  (coda, frame, gate pass/fail, tool ready), mai numeri inventati.

Stato onesto: i blocchi esistono (engine 2.5D, ORBIT 3D three.js,
Godot, envfx, catalogo 23 tool reparti, coda/QA/pannello); il lavoro
continuo e' collegarli sempre piu' in automatico sotto i due gate.
