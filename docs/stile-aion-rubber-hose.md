# Stile AION Rubber-Hose — stile ufficiale semplice

Scelto da Mirko (opzione 4, retro rubber-hose): uno stile cartonato
**semplice da riprodurre sempre uguale**, invece di inseguire dettaglio
dipinto che il motore riproduce male. È il **default** di
"descrivi il video"; dipinto/classico resta opzione esplicita
("stile Disney", "dipinto").

## Regole

- **Arti a tubo flessibili** (rubber-hose): curve senza gomiti né giunture,
  si piegano come gomma. **Guanti bianchi** vintage con dita a salsiccia.
- **Occhi pie-cut**: ovali bianchi grandi, pupilla nera con spicchio bianco.
- Forme tonde e grandi, contorno spesso viola scuro `#2B1B54`, mai nero puro.
- Palette firma limitata: rosa `#FF5CA8`, viola `#7C4DFF`, giallo sole
  `#FFC928`, azzurro `#40C4FF` + crema/neutri. Colore piatto, una ombra
  morbida, un riflesso. Niente texture.
- Bocche semplici (6 espressioni: felice, determinato, spaventato, trionfo,
  sorpreso, arrabbiato), proporzioni testa/corpo fisse per personaggio.
- Identità AION intatta: criniera gialla, muso squalo azzurro allungato,
  dente d'oro, smoking nero, cravatta gialla a macchie, guanti bianchi.
  Cricetino pesca con dentoni, papera gialla con ala azzurra.
- Sfondi vintage semplici, 3 piani di profondità (lontano/medio/primo piano),
  cel a strati: sfondo → personaggi → effetti → primo piano.
- Effetti vocabolario: linee velocità, stelle, sbuffi di polvere, coriandoli.
- Timing rimbalzante: squash & stretch marcato, bob continuo, mai bloccato.
- Niente testo nelle scene.

## Sistema di riproducibilità

`studio/simple_style_25d.py`: personaggi costruiti da **parti riutilizzabili**
(occhi pie-cut, bocche, arti a tubo, guanti, code, accessori) disegnate
proceduralmente da cerchi/ellissi. Stesse parti = stessa identità in ogni
frame ed episodio, render veloce a 30fps veri, deterministico (QA hash).

Cast: AION, criceto, papera, cavernicolo, gorilla + piloti banana, fragola,
pinguino, cipolla. Sfondi: arena e vulcano semplici a strati.
Pose: idle, corsa, salto, esulta, colpito.

```bash
python3 studio/simple_style_25d.py --scene gara-vulcano --out gara.mp4
python3 studio/simple_style_25d.py --sheet scheda-stile.png
python3 studio/simple_style_25d.py --qa
```

## Sì / No

- SÌ: forme tonde, pochi colori, contorno spesso, arti curvi, guanti bianchi.
- NO: dettaglio pittorico, texture, gradienti complessi, proporzioni che
  cambiano, testo in scena, personaggi copiati da altri cartoni.
