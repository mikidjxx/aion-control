# Script di automazione AION-STUDIO

Libreria di piccoli script Python per automatizzare il lavoro ripetitivo
intorno al motore 2.5D: piani episodio, stagione in blocco, schede asset,
pack social, controllo qualità, coda di render, backup, preparazione
import, pulizia, salute ambiente e benchmark.

Regole comuni a tutti gli script:

- **Spesa zero, tutto in locale**: solo libreria standard Python, Pillow,
  numpy e ffmpeg (chiamato come programma esterno).
- **Nessuna pubblicazione**: il pack social e la preparazione import
  creano solo file e manifesti locali. YouTube è escluso; il caricamento
  resta manuale dal pannello aion-control (libreria/import).
- **Sicuri per costruzione**: ogni script accetta `--dry-run` (prova a
  vuoto: mostra cosa farebbe senza scrivere/cancellare nulla). La
  pulizia è in prova a vuoto per impostazione predefinita e cancella
  solo con `--esegui`.
- **Log in italiano semplice** e `--help` in italiano per ogni script.
- **Moduli opzionali**: se `studio/design_tools/` o
  `studio/autonomy_fast_lane_25d.py` sono presenti vengono usati/segnalati;
  se mancano, gli script usano le funzioni locali o preparano solo il
  piano, spiegandolo in italiano senza bloccarsi.
- Serie **AION ORBIT senza voci**: caption e piani lo dichiarano
  esplicitamente, il controllo qualità è solo visivo.

## Tabella degli script

| Script | Cosa fa | Esempio di comando |
|---|---|---|
| `studio/scripts/episodio_da_descrizione.py` | Da una descrizione libera crea il piano episodio: schede personaggio in tre viste, ambiente vuoto, keyframe inizio/fine, clip brevi con beat 0-3s/3-6s/6-10s, max due protagonisti, vincoli espliciti. Con `--render` chiama la fast lane autonoma se integrata. | `python3 studio/scripts/episodio_da_descrizione.py --titolo "Pianeta Calzini" --descrizione "Leo insegue un calzino gigante con Mia" --dry-run` |
| `studio/scripts/stagione_batch.py` | Prepara in blocco i piani di un'intera stagione da lista `.txt` (`Titolo \| descrizione`) o `.json`; riprendibile, salta gli episodi già fatti. | `python3 studio/scripts/stagione_batch.py stagione.txt --uscita stagione` |
| `studio/scripts/schede_asset.py` | `foglio`: griglia etichettata di immagini (tre viste/varianti). `ritaglio`: rende trasparente lo sfondo chiaro e ritaglia ai bordi (cutout per il motore). | `python3 studio/scripts/schede_asset.py foglio asset/leo --uscita leo-scheda.png` · `python3 studio/scripts/schede_asset.py ritaglio leo.png` |
| `studio/scripts/pack_social.py` | Copertina dal fotogramma scelto, caption inglese + variante italiana, hashtag, export 9:16 / 1:1 / 16:9 con sfondo sfocato. Non pubblica nulla. | `python3 studio/scripts/pack_social.py episodio.mp4 --titolo "Sock Planet Chaos"` |
| `studio/scripts/qa_contact_sheet.py` | Contact sheet con un fotogramma ogni 2 secondi + metriche di dinamismo (moto medio, frazione ferma) e verdetto; codice di uscita 1 se troppo statico, per le catene automatiche. | `python3 studio/scripts/qa_contact_sheet.py episodio.mp4 --uscita qa` |
| `studio/scripts/render_farm.py` | Coda di render a segmenti in JSONL: aggiungi/esegui/stato, ripresa dopo interruzioni, rigenerazione del solo segmento bocciato dal QA. Comandi come lista, mai shell. | `python3 studio/scripts/render_farm.py aggiungi --nome "ep3 clip2" -- python3 studio/render.py clip2` poi `python3 studio/scripts/render_farm.py esegui` |
| `studio/scripts/backup_asset.py` | Backup versionato con data/ora (mai sovrascritture) e `manifesto.json` con impronte SHA-256; `--verifica` ricontrolla l'integrità. | `python3 studio/scripts/backup_asset.py asset --destinazione backup` |
| `studio/scripts/prepara_upload.py` | Manifesto locale per libreria/import del pannello: titolo, formato, durata, dimensione, hash, caption e hashtag. Nessun caricamento in rete. | `python3 studio/scripts/prepara_upload.py episodi-pronti --uscita manifesto-import.json` |
| `studio/scripts/pulizia.py` | Elenca i file intermedi di render (frame temporanei, `.tmp`, segmenti…) e lo spazio liberabile. Predefinito: prova a vuoto; cancella solo con `--esegui`, mai i video finali. | `python3 studio/scripts/pulizia.py lavoro/` (prova) · `python3 studio/scripts/pulizia.py lavoro/ --esegui` |
| `studio/scripts/health_check.py` | Controlla Python, Pillow, numpy, ffmpeg/ffprobe, moduli del motore in `studio/` (rack), design tools/fast lane e disco libero. | `python3 studio/scripts/health_check.py` |
| `studio/scripts/benchmark.py` | Benchmark leggero: ridimensionamento Pillow, differenze fotogrammi numpy e, con `--ffmpeg`, mini codifica di prova 720×1280. | `python3 studio/scripts/benchmark.py --ffmpeg` |
| `studio/scripts/_common.py` | Utilità condivise: log in italiano, `--dry-run`, percorsi, hash, sonda video ffprobe, rilevamento design tools/fast lane. Non si esegue da solo. | — |

## Flusso tipico di un episodio

1. `episodio_da_descrizione.py` → piano con beat e keyframe.
2. `schede_asset.py` → schede personaggio e cutout pronti.
3. Render (motore/fast lane), magari in coda con `render_farm.py`.
4. `qa_contact_sheet.py` → contact sheet ogni 2s e cancello dinamismo;
   se boccia, rigenerare solo il segmento fermo.
5. `pack_social.py` → copertina, caption EN/IT, hashtag, formati.
6. `prepara_upload.py` → manifesto per l'import manuale nel pannello.
7. `backup_asset.py` per gli asset, `pulizia.py` (prima in prova) per
   gli intermedi.

## Test

```bash
python3 -m unittest studio.test_scripts_25d -v
```

Test leggeri: aiuto/import di ogni script, dry-run senza scritture,
metriche QA su fotogrammi sintetici (fermi vs in movimento), testi del
pack social, piano episodio, ripresa della coda render, pulizia sicura.
