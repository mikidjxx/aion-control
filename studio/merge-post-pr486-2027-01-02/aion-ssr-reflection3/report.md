# SSRReflection3 — Screen Space Reflection dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa ho integrato
Modulo originale `ssr_reflection3.py` (numpy/Pillow, CPU): ray marching in screen
space contro il depth buffer (18 passi, thickness per gli hit), normale acqua
perturbata da onde animate, pavimento basalto bagnato rugoso con blur tipo mip,
Fresnel Schlick, fade ai bordi e fallback ambiente dove il raggio esce dallo
schermo (limite noto e dichiarato dell'SSR). Meccanismi generici ricostruiti
originalmente; riferimenti solo per ruolo/licenza: Godot MIT, three.js MIT,
Blender GPL solo esterno. Nessun codice copiato.

Superfici riflettenti: fossato acqua turchese (rugosità 0,12) e piattaforma
basalto bagnata (rugosità 0,45), copertura 41,9% del frame. Hit rate sui pixel
riflettenti 96,3%, Fresnel medio 0,167.

## Proof misurata
Video 2,0s 540×960, 24 frame nativi 12fps, output 24fps duplicazione dichiarata,
ffprobe 48 frame, frozen 0, motion medio 2,342.
Prima → dopo: saturazione 0,5847 → 0,5787 (benchmark Mecha Cat 0,337 PASS),
contrasto 0,1804 → 0,1681 (0,155 PASS), dettaglio 0,0131 → 0,0126
(soglia monitor 0,025 / benchmark 0,0562 FAIL: i riflessi ammorbidiscono).
Gate pixel FAIL su dettaglio. Invarianti ok: Aion sinistra 2,6m, 1 dente oro,
cravatta oro, testa grigio-blu via ciano; rivale destra 4,2m scala 1,615, solo
occhio destro anatomico rosso, sinistro cicatrice; esattamente 1 megalodonte;
niente testo in scena.

Iterazioni oneste: v1 riflessi quasi invisibili (Fresnel debole), corretta
alzando forza/Fresnel; un run ucciso da timeout VM contesa ha troncato il video
(48 byte), rigenerato e riverificato con ffprobe.

## Gap onesto
Monitor film-3D resta FAIL: SSR vero e misurato ma su scena proof schematica
piatta, personaggi disegnati, niente sculpt/skinning/strand. L'SSR riflette solo
ciò che è già a schermo: fuori campo serve fallback cubemap/env. Prossimo:
applicare `ssr()` su plate sculpt/GLB v004 con depth+normali reali Godot/Blender,
hi-z tracing e temporale per stabilità, nel merge raggruppato con approvazione
Mirko (modulo + gate + report, PNG/MP4 fuori repo).
