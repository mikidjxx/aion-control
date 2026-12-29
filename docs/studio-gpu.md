# AION Studio — laboratorio GPU esterno (beta, disattivato per impostazione predefinita)

Il laboratorio FastWan 2.2 TI2V 5B di `studio/motion.py` accetta ora un dispositivo CUDA già allocato. Il percorso CPU resta quello predefinito e conserva il comportamento precedente. Non vengono creati notebook, VM, crediti o istanze GPU; lo script non ha credenziali cloud e non scarica modelli.

## Prima prova, a costo zero

1. Verificare nel pannello del provider che la risorsa GPU sia già disponibile e gratuita, senza fatturazione oltre la quota. Il controllo GPU di AION non certifica il costo.
2. In un laboratorio esterno conforme ai termini del servizio, predisporre Python, PyTorch con CUDA e bfloat16, Diffusers, Transformers, OpenCV, Pillow, numpy, ffmpeg e i pesi locali usati dal laboratorio CPU. Non usare il computer di Master. Non trasferire i Secret a un ambiente pubblico.
3. Trasferire esclusivamente `job.json`, il disegno originale `s01.png` e i file del laboratorio che servono. Servono almeno 20 GiB di VRAM libera e RAM sufficiente per tenere i modelli in memoria sul processore. Il limite è prudenziale, non una garanzia contro OOM.
4. Eseguire un solo campione:

```bash
python studio/motion.py /path/weights /path/job s01 --device cuda --confirm-free-gpu --max-scenes 1
```

La conferma è una dichiarazione esplicita dell'operatore, non una certificazione automatica della fatturazione. Non attivare alcuna GPU se i costi non sono verificati. Il percorso CUDA si ferma se manca CUDA, bfloat16 o la memoria minima; in caso di errore non passa ad un altro servizio. I tre modelli principali occupano la GPU uno alla volta; correzione colore ed upscaling restano CPU. I pesi devono essere già presenti e vengono caricati in modalità offline.

Il risultato atteso è `s01.mp4` (1080x1920, 24 fps) e il file grezzo `s01.film.mp4`. Controllare identità dei personaggi, movimento reale, durata, fotogrammi difettosi, tempo impiegato e quota residua. Il montatore già legge questi file dalla cartella del laboratorio.

## Accettazione

- Prova di rendering CUDA effettiva, con almeno una clip valida e controllo umano.
- Verifica che il costo incrementale sia zero e la quota disponibile.
- Solo dopo, procedere per piccoli lotti (`--max-scenes` esplicito) e misurare le prestazioni.
- Senza selezione esplicita, il laboratorio CUDA riprende dalla prima scena mancante; per impostazione predefinita fa al massimo una scena. Specificando `sNN` limita il lotto alle scene indicate.

La modalità locale non è ancora una nuova coda automatica Cloudflare. Agnes AI e Hugging Face restano il percorso attuale; le diagnostiche Saturn e ModelScope rimangono separate. Non si presume che questi account offrano una GPU compatibile o gratuita.

Test offline della politica e sintassi:

```bash
python3 -m unittest discover -s tests -p test_motion_runtime.py
python3 -m py_compile studio/motion.py studio/motion_runtime.py
```

