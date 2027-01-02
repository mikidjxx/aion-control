# RenderProsp1 — rendering, prospettive, camera, ambienti giochi moderni

Camera prospettica vera 1/Z: dolly-in + arco laterale + FOV 58→44 in una mossa continua.
Ambiente arena vulcano con fog atmosferica, bloom emissivi, raggi volumetrici, riflessi acqua,
lava emissive, pubblico istanziato, braci, torce, foreground e vignetta.

- Saturazione 0.602 → 0.673; gradiente 0.0023 → 0.0286; contrasto 0.154 → 0.216
- Parallasse px: {'cielo_vulcano_Z-60': 57.73386368926688, 'tribune_Z-24': 79.33015740272998, 'personaggi_Z0': 199.5664558515801, 'foreground_Z10': 545.9408896577822}
- Video 36 frame nativi 12fps, output 24fps duplicazione dichiarata, frozen 0, motion 21.837
- Gate pixel: True; semantico film-3D FAIL onesto (personaggi stilizzati, non sculpt).
Zero spend, nessun merge.
