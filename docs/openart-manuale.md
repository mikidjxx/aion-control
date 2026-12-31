# OpenArt — percorso secondario MANUALE

> **MANUALE, mai automatico.** Come Hugging Face e simili, OpenArt è un
> percorso secondario che attivi tu, una finalizzazione alla volta. AION non
> crea account, non si abbona, non spende, non usa chiavi e non chiama
> OpenArt: esporta un pacchetto locale e ricompone le clip che restituisci.

## Cos'è OpenArt (e quanto costa, onestamente)

OpenArt è uno studio AI a pagamento per immagini e video: **Characters**
coerenti tra le scene, **Director** multi-shot con storyboard, e modelli
video come Veo, Kling, Sora e Wan secondo il piano. Il piano Starter costa
circa **14 $/mese**; i nuovi account possono ricevere **crediti gratuiti** di
prova. Prezzi, crediti e modelli inclusi cambiano: verifica sempre sul sito
prima di generare.

Limiti da sapere prima:

- **I token Muse non possono pagare OpenArt.** Se generi lì, paghi tu con il
  tuo piano/crediti OpenArt. Il motore AION spende 0.
- **Nessuna API REST pubblica** usabile da AION: niente invii automatici.
- Un **server MCP** risulta riservato ai piani a pagamento; AION non lo usa.
- La qualità dipende dal modello e dal piano che scegli in OpenArt. Il
  pacchetto AION impone regia e coerenza (7 regole), non garantisce il
  risultato: controlla ogni clip e rigenera solo quella difettosa.

## 1. Esporta il pacchetto (locale, gratis)

```bash
python3 studio/openart_manual_25d.py --brief "La Sfida delle Tre Stelle" \
  --duration 40 --export-openart pacchetto-openart --zip
# equivalente dal Director System:
python3 studio/director_system_25d.py --duration 40 \
  --export-openart pacchetto-openart --zip
```

Il pacchetto contiene:

| Cartella | Contenuto |
|---|---|
| `01-personaggi/` | Schede personaggio fronte/lato/retro (`.png`) + scheda `.md` per creare i Characters |
| `02-ambiente/` | Plate dell'arena AION vuota, identica in ogni clip |
| `03-keyframe/` | Keyframe inizio/fine di ogni clip |
| `04-prompt/` | Prompt `.txt` per clip (7 regole) + spec `.json` (durata, formato 9:16, fps, camera, beat, vincoli) |
| `05-clip-restituite/` | Dove metti le clip scaricate, rinominate `shot-00.mp4`, `shot-01.mp4`, … |
| `06-qa/` | Contact sheet ogni 2s e `qa-openart.json` dopo il composite |
| root | `README-OPENART.md` (passo passo), `openart-package.json`, `piano-regia.json` |

Ogni prompt segue la ricetta di regia: immagini prima (schede/plate/
keyframe), clip corta con **una sola azione** e massimo due protagonisti,
**beat a tempo** (schema 0–3s / 3–6s / 6–10s su clip da 10s, scalati sulla
durata reale), **un solo movimento camera**, **fisica concreta** (superficie,
attrito, equilibrio, particelle) invece di aggettivi vuoti, e **vincoli
espliciti**: anatomia stabile, nessun personaggio extra, nessuna apparizione
improvvisa, **NO TEXT** (nessun testo, lettera o cartello in scena).

## 2. Usa il pacchetto in OpenArt (a mano)

1. **Characters**: per ogni scheda in `01-personaggi/` crea un Character in
   OpenArt caricando la `.png`, con il nome indicato nella `.md`. Riusa lo
   stesso Character in ogni shot: è così che l'identità resta coerente.
2. **Director/storyboard**: crea un progetto multi-shot con uno shot per
   clip, nell'ordine della tabella in `README-OPENART.md`.
3. Per ogni shot imposta formato e durata dalle spec, scegli un modello
   video incluso nel tuo piano, allega plate, keyframe inizio/fine e i
   Characters dei protagonisti, e incolla il prompt da `04-prompt/`.
4. Genera **una clip alla volta** e controllala: anatomia, personaggi extra,
   apparizioni, testo inventato. Difettosa? Rigenera **solo quella**.
5. Scarica le clip approvate e rinominale esattamente `shot-00.mp4`,
   `shot-01.mp4`, … dentro `05-clip-restituite/`.

## 3. Re-import e composite (locale, gratis)

```bash
python3 studio/openart_manual_25d.py \
  --composite-openart pacchetto-openart --out episodio-openart.mp4
```

Il motore ricompone le clip restituite con titolo, didascalie e audio a beat
del Director System (stesso spirito dell'hook `--composite` delle shotlist
film), crea la **contact sheet QA ogni 2 secondi** in `06-qa/` e scrive
`06-qa/qa-openart.json`.

- Clip **mancante o illeggibile** → sostituita dal **fallback procedurale**
  del motore: l'episodio esce comunque completo.
- Il segmento viene segnalato in `defective_segments` con l'istruzione per
  rigenerare **solo quello shot** in OpenArt, sostituire il file e rilanciare
  il composite. Gli altri segmenti non si toccano.

## Pannello

Nel pannello di controllo OpenArt compare tra le **combo secondarie · solo
manuali** (`SECONDARY_COMBOS` in `src/control-panel.mjs`, `automatic:false`,
`manualOnly:true`): il pulsante mostra solo le istruzioni, non parte nessuna
automazione e nessuna spesa.
