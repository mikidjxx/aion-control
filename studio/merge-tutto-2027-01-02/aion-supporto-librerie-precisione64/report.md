# Supporto Librerie — precisione 64 strati

Richiesta Mirko: strati tipo 64, non 7, piu' preciso. Applicato alle librerie.

- 64 controlli per ricetta = 8 famiglie x 8: identita', struttura/hash,
  compatibilita' scena, leggibilita' camera/acting, coerenza narrativa,
  diversita' locale (Hamming vicino), bilanciamento vocabolario, pronto-scena.
- Vecchio gate ~7 strati: 1024/1024 PASS, zero discriminazione.
- Gate 64: score medio 58.14/64, min 53, max 61,
  tier A(>=60) 113, B(56-59) 880, C(<56) 31.
- Selezione precisa top256: score medio 59.48/64, copertura
  vocabolario piena su tutti i 13 assi: True {'cielo': '12/12', 'vulcano': '8/8', 'tribune': '6/6', 'pubblico': '10/10', 'fossato': '6/6', 'piattaforma': '8/8', 'foreground': '8/8', 'luce': '10/10', 'camera': '8/8', 'vfx': '12/12', 'acting': '10/10', 'transizione': '12/12', 'grade': '8/8'}.
- Audit incrociato Exp3 palette/materiali/suoni nel gate.json (id unici,
  hex validi, roughness/saturazione in range, LUFS -14).
- Gate PASS: True.

Gap onesto: precisione di selezione e coerenza della libreria, non qualita'
film-3D. Ogni ricetta selezionata deve passare gate monitor Mecha Cat
applicata in scena Godot/Blender. Merge raggruppato con approvazione Mirko:
script + gate + report + selezione top256.
