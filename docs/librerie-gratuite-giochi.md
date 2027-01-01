# Librerie gratuite e motori gioco — AION

Verifica 2027-01-01. Regola: retrieve-first, zero spese, niente account
creati da AION, niente scraping vietato, licenza per asset quando la
fonte non è CC0 uniforme. Modulo: `studio/free_libraries_25d.py`.

## Fonti asset/modelli

| Fonte | Licenza | Commerciale UE | Automazione AION |
|---|---|---|---|
| Poly Haven | CC0 modelli/texture/HDRI | sì, credito non richiesto | API ufficiale senza chiave, User-Agent AION; credito visibile se si mostra API live |
| ambientCG | CC0 materiali PBR/HDRI/modelli | sì | API v3 senza chiave, cache locale |
| Kenney | CC0 kit GLB/FBX/OBJ, sprite/UI/audio | sì | pack manuali scelti, poi catalogo retrieve-first |
| Quaternius | CC0 o QAL per pack | sì; QAL vieta redistribuzione file grezzi | pack manuali, licenza pack registrata |
| Sketchfab CC | per modello | solo CC0/CC-BY; mai NC/ND/Standard/Editorial/NoAI | download con account Mirko; attribuzione segue asset |
| Mixamo | Adobe royalty-free | film/giochi sì; vietata redistribuzione grezzi e training AI | manuale con Adobe ID Mirko, umanoidi bipedi |
| OpenGameArt | per asset CC0/CC-BY/CC-BY-SA/OGA-BY/GPL | solo CC0/CC-BY accettati da AION | verifica manuale licenza |
| itch.io free | per pack, prezzo 0 non è licenza | solo CC0/CC-BY espliciti | verifica manuale campo Asset license |
| Hugging Face | per modello | Apache/MIT sì; Hunyuan/MiniMax esclusi UE; FLUX dev/klein9B non commerciali | API modelli, gate licenza |

## Motori gioco (stessa tecnologia, riusata per i cartoni)

- **Godot MIT**: principale AION, già nel motore, glTF, Movie Maker.
- **three.js/Babylon MIT/Apache**: WebGL headless già nel motore.
- **Blender GPL**: output liberi, Rigify e glTF inclusi; addon gratuiti
  GPL; Auto-Rig Pro a pagamento escluso (zero spese).
- **Defold** licenza propria gratis, **Bevy** MIT/Apache ECS Rust,
  **O3DE** Apache/MIT pesante: riserve, non duplicare Godot.
- **Unity** Personal gratis sotto $200k ricavi/fondi, account richiesto.
- **Unreal** gratis fino a $1M per prodotto, poi royalty 5%: benchmark
  qualità, non percorso principale.

## Import e QA

glTF/GLB diretto Godot/three/Babylon/Blender; FBX via Blender con
retarget Mixamo/Rigify verso Skeleton3D; OBJ + PBR in Blender poi GLB;
texture/HDRI EXR/HDR con esposizione calibrata. QA: formato, hash,
zip senza path pericolosi, mappe PBR presenti, scala metri Y-up,
licenza promossa dal gate prima di entrare in catalogo.

Fonti: polyhaven.com/our-api e license; docs.ambientcg.com/api/v3 e
license; Kenney/Quaternius pagine licenza pack; sketchfab.com/developers
download-api guidelines; Adobe Mixamo FAQ/terms; OpenGameArt FAQ;
itch.io asset license; model card Hugging Face; pagine licenza motori.
