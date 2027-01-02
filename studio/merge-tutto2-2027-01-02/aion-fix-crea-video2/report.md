# FixCreaVideo2 — creazione video: tasti rotti e interfaccia

Base analizzata: `aion-flow-merge-work/public/index.html` (post PR #477, pagina `#engine` Crea video).
Zero spend, nessun merge, nessun click live (login token Mirko richiesto).

## Tasti/cose che non funzionavano (trovati nel codice)
1. **Select «Stile» morta**: veniva disegnata ma mai letta nel submit; al re-render si azzerava.
2. **Contatore caratteri fermo**: scrivevi nella descrizione e restava `0 / 500`.
3. **Chip «Vince…»/mood azzerati**: il submit descrizione ricostruiva gli overrides da zero.
4. **Doppio click = doppio job** (form manuale e retry): nessun disable, nessun feedback, sembrava tasto morto.
5. **Refresh rubava il focus** dagli `<input>` (titolo ecc.): `writing()` copriva solo textarea/select.
6. **Piano vecchio, testo nuovo**: cambiavi descrizione dopo il piano e «metti in coda» accodava un video diverso da quello visto.
7. **Crash potenziale pagina**: campo `lines` con default non-array → `p.default.join` esplodeva e Crea video non si disegnava.
8. Numeri vuoti/non validi accodati come `NaN` senza avviso; preview mood non sincronizzata all'apertura.

## Fix (`fix_crea_video.py`, patch idempotente con ancoraggi verificati)
- Stile letto, salvato subito al cambio e ri-selezionato dopo re-render; durata/formato/stile persistiti.
- Contatore live `x / 500`; chip preservati nel submit.
- Busy guard su descrizione/coda; pulsanti disabilitati con testo «Sto capendo…» / «Accodamento…» / «Rimetto in coda…», riabilitati su errore.
- Testo cambiato dopo il piano → ricontrollo piano prima di accodare, con avviso in italiano.
- `writing()` include INPUT: il refresh non interrompe più la scrittura.
- Validazione numeri con avviso nominato; default `lines` sicuro; `value` esplicito sulle option.
- Interfaccia: touch target 48px, font 16px su campi (niente zoom iOS), textarea più alta/leggibile,
  griglia una colonna su mobile, CTA principale sticky in basso su telefono, stato disabled visibile.

## Gate
`gate.py`: **PASS 17/17** — patch su copia temporanea, idempotenza (seconda applicazione: nessuna modifica),
sintassi JS `node --check` prima/dopo, 11 assert funzionali, PNG prima/dopo.
Prima iterazione FAIL onesta (parentesi in più nel form manuale) corretta e ri-verificata.

## Gap onesto
- Patch **non ancora applicata live**: va nel merge raggruppato con approvazione Mirko
  (`python3 fix_crea_video.py public/index.html`), poi verifica click reali dietro login.
- Se il backend `engine-25d` ignora `overrides.style`, lo stile arriva ma va agganciato lato Worker.
- La pagina resta densa (runner/always-on/job sotto): questa patch sistema Crea video, non ridisegna tutto il sito.
- PNG è uno schema prima/dopo dichiarato, non uno screenshot live.
