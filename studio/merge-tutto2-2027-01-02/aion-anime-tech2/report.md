# AnimeTech2 — tecnologie anime dentro AION

Modulo originale `anime_tech.py` (numpy/PIL, zero spend): cel shading 3 toni, outline inchiostro da gradiente, speed lines radiali shonen mascherate ai bordi, impact frame ai picchi (0,67 flash/s), smear frame direzionale, sparkle/braci a croce, limited animation on-twos, color script ombre viola/alte luci oro.

Software anime gratuiti di riferimento meccanismi (non copiati, integrabili come processi esterni): OpenToonz BSD (inbetweening/xsheet), Krita GPL-3 (pittura/pattern), Synfig GPL-3 (cutout), Blender Grease Pencil GPL-3 (2D in 3D), Inkscape GPL (vettoriale). Codice qui originale.

Proof: 36 frame 540×960 12fps da rig+mani grandi, output 24fps duplicazione dichiarata, 3,0s ffprobe verificato.
Gate: saturazione 0,366→0,447 (benchmark Mecha Cat 0,337), contrasto 0,195→0,217 (0,155), dettaglio 0,007→0,0114 (benchmark 0,0562 FAIL), motion 18,69, frozen 0, gate_pixel PASS (sat/contrasto/frozen).

Gap onesto monitor film-3D FAIL: post anime su mesh primitive, alte luci petto rivale bruciate rosa da cel+color script, outline a macchie, speed lines grafiche. Prossimo: cel/outline in shader Godot/Blender su sculpt/strand, soglie per materiale, highlight rolloff prima del cel. Merge raggruppato con approvazione Mirko: anime_tech.py+proof.py+gate+report, binari fuori repo.
