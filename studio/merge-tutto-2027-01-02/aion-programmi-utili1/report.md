# ProgrammiUtili1 — programmi gratuiti integrati in AION

Gate **PASS 7/7**, zero spend, nessuna carta, nessun merge.

## Programmi integrati

1. **xatlas 0.0.11 — MIT**
   - Uso AION: UV unwrap automatico per bake materiali, lightmap e texture painting.
   - Proof: mesh arena stilizzata 74 vertici / 96 triangoli → atlas 111 vertici, UV dentro [0,1], area UV 0,631309.
   - Licenza: https://github.com/jpcy/xatlas

2. **Manifold / manifold3d 4.0.0 — Apache-2.0**
   - Uso AION: booleani mesh watertight per arena, rocce, props e forme pulite senza buchi.
   - Proof cubo/sfera: unione volume 8,835687, differenza 1,638331, intersezione 6,361669; errore identita volumi 8,88e-16.
   - Licenza: https://github.com/elalish/manifold

3. **Colour Science 0.4.7 — BSD-3-Clause**
   - Uso AION: conversioni sRGB/XYZ/Lab, delta E CIE2000, palette e LUT precise.
   - Proof palette AION: deltaE oro/rosso 31,714; blu squalo/turchese fossato 47,341; stesso colore deltaE 0.
   - Licenza: https://raw.githubusercontent.com/colour-science/colour/develop/pyproject.toml

Tutte le licenze permettono uso commerciale in Italia con notice/attribuzione richiesta dalla licenza. Nessun peso IA, nessun asset esterno, nessun servizio a pagamento.

## Integrazione

- Wrapper riusabile: `programmi_utili.py` con `uv_unwrap`, `boolean_solid`, `srgb_to_lab`, `delta_e_2000`.
- Vendor installato fuori repo in `~/workspace/aion-programmi-utili1/vendor` (333 MB con dipendenze numpy/scipy/pillow).
- Installazione riproducibile in `requirements.txt`.
- Esecuzione proof isolata dai pacchetti sistema incompatibili:
  `PYTHONPATH=$HOME/workspace/aion-programmi-utili1/vendor:$PWD python3 -S proof.py`

## Gap onesto

Proof tecnica reale su mesh arena stilizzata e solidi booleani, non salto film-3D. Valore: UV bake affidabili, forme booleani pulite e controllo colore preciso da applicare a GLB v004/sculpt/strand e palette arena. Nel merge raggruppato con approvazione Mirko: wrapper, proof, gate, registro, requirements e report; vendor fuori repo.
