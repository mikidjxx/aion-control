# ShaderAmbienti2 — shader ambientazioni dentro AION

Modulo originale `shader_ambienti2.py` (numpy/Pillow, zero spend, niente carta,
nessun asset/codice esterno, nessun merge): shader procedurale ambientazioni
arena vulcano con stessa matematica esportata come GLSL (`GLSL` nel modulo)
per Godot/WebGPU.

Strati shader: gradiente cielo navy/viola, banda turchese orizzonte, aurora
animata verde/viola, stelle hash, luna con glow e crateri fbm, 3 vulcani con
lava emissiva pulsante e crateri, tribune con pubblico hash che ondeggia e
rim oro, fossato turchese con riflessi speculari animati e 1 pinna
megalodonte con scia, piattaforma basalto fbm con fughe, crepe lava pulsanti
e anello oro, nebbia di profondità, god rays diagonali, braci, micro-grana,
tonemap filmico. Animazione proof: plate shader cachata una volta + strati
animati economici (aurora, scintillio acqua, pulso lava, braci, pinna),
principio cache già usato dal motore per non ricalcolare tutto a ogni frame.

## Gate misurato (gate.json)
- Prima piatto: saturazione 0,4841, dettaglio 0,0020, contrasto 0,0945.
- Dopo shader: saturazione **0,5656**, dettaglio **0,0326**, contrasto **0,1760**.
- Benchmark Mecha Cat: 0,337 / 0,0562 / 0,155. Soglie monitor: 0,30 / 0,025 / 0,14.
- **Gate pixel PASS** (3/3 sopra soglia monitor; dettaglio 58% del benchmark pieno).
- Proof video 2,0s 540×960, 24 frame nativi 12fps, output 24fps duplicazione
  dichiarata, motion medio 1,287, **0 congelati**, ffprobe verificato.
- Invarianti: Aion sinistra 2,6m, 1 dente oro, cravatta oro; rivale destra
  4,2m scala 1,615, solo occhio destro anatomico rosso, cicatrice sinistra;
  esattamente 1 megalodonte; niente testo.

Iterazione onesta: prima versione dettaglio 0,0184 FAIL soglia monitor;
corretto in scena (basalto fbm più contrastato, fughe piattaforma, riflessi
acqua più fitti, micro-grana più fine) fino a 0,0326 PASS. Un primo run
completo è andato in timeout per contesa VM: risolto con plate cachata.

## Gap onesto
Monitor film-3D resta **FAIL**: è uno shader di ambientazione su personaggi
proof primitivi (forme/acting < 85), pubblico a confetti hash, fughe
piattaforma troppo regolari, fossato ad anello piatto. Valore = strati
ambientali riutilizzabili e GLSL pronto da agganciare a scena Godot/Blender
su sculpt/strand veri, con dettaglio ambientale sopra soglia monitor senza
post cosmetico. Prossimo: portare GLSL in Godot su arena GLB, pubblico
instanziato vero, acqua con normale animata e riflesso personaggi.

Nel merge raggruppato con approvazione Mirko: `shader_ambienti2.py` +
`gate.json` + `report.md`; PNG/MP4 fuori repo.
