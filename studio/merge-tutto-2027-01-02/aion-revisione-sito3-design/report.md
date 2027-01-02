# Revisione Sito3 — Design, mobile/desktop, chiarezza cartoon, accessibilità

Data verifica: 2027-01-02. Sito live https://aion-control.mikistassi97.workers.dev/ HTTP 200, HTML 1.405.040 byte, titolo AION Studio. Zero spend, nessun merge, nessuna modifica al sito.

## Punteggi
- Chiarezza flusso 1 Crea / 2 Importa / 3 Pubblica / 4 Libreria: 82/100
- Grafica cartoon / identità: 86/100
- Desktop: 80/100
- Mobile: 68/100
- Accessibilità: 64/100
- Performance percepita: 58/100

## Cosa funziona
- `lang="it"`, viewport mobile, meta description e theme-color presenti.
- Struttura semantica: 1 main, 5 nav, header, footer, 1 h1, 13 h2, 35 h3.
- 42 aria-label, 21 role, aria-current ed aria-expanded presenti; 14 img con 14 alt; 30 label per 18 input.
- Focus visibile: 9 regole :focus, nessun outline:none.
- Reduced motion rispettato: 7 riferimenti prefers-reduced-motion contro 15 keyframes.
- Contrasti principali ottimi: testo #1b1333 su #fffaf0 = 17.0:1; muted 7.55:1; blu 7.36:1; giallo cartoon 12.25:1; stati ok/stop/warn 6.1–6.9:1.
- Responsive reale: breakpoint 480/560/760/800/900/1120/1200px.
- Identità cartoon forte e coerente: giallo #ffd23f, viola #7c5cff, navy scuro, bordi spessi, ombre offset, mascotte/logo riconoscibili.

## Problemi prioritari
1. **Touch target piccoli (mobile):** pulsanti base padding 9px 13px con font spesso 13px → altezza stimata ~35px, sotto il minimo consigliato 44px. Su iPhone Mirko rischia tap mancati, coerente con il problema tasto Pubblica già visto.
2. **Testi piccoli:** 30 dichiarazioni font-size ≤12.5px (11px×9, 12px×18, 12.5px×3). Badge/meta poco leggibili su mobile.
3. **Contrasto secondario debole:** bianco su viola #7c5cff = 4.35:1 (sotto 4.5 AA per testo normale); grigio off #8d80ab su crema = 3.48:1.
4. **Peso pagina:** 1,4 MB HTML unico, circa 1,0 MB di immagini data-URI inline (keyframe Flow). Primo caricamento mobile lento, niente cache separata per le immagini.
5. **Densità desktop:** molte sezioni/card e 65 pulsanti + 61 link nel DOM: cockpit ricco ma rischio sovraccarico visivo; la gerarchia 1-2-3-4 va tenuta dominante sopra gli strumenti secondari.
6. **Feedback azioni:** dopo fix PR #474 il tasto Pubblica dà feedback; estendere lo stesso pattern (disabilita + stato + esito) a tutti i pulsanti azione lunghi.
7. **Form mobile:** nessun inputmode dichiarato; aggiungere inputmode/autocomplete coerenti (token, URL, numeri) e font input ≥16px per evitare zoom iOS.

## Fix consigliati in ordine
1. min-height:44px e padding verticale maggiore per button/a azione su ≤800px.
2. Base testo mobile 15–16px, meta minimo 13px, mai 11px per informazioni operative.
3. Viola testo: scurire a circa #6d28d9 (già in palette) o testo scuro su viola chiaro; off-state non usare per testo essenziale.
4. Spostare keyframe/immagini pesanti fuori dall'HTML inline con cache lunga, o ridurli; obiettivo HTML <600KB.
5. Home: 4 passi grandi prima, strumenti secondari collassati sotto; una sola azione primaria gialla per schermata.
6. Pattern feedback unico per ogni azione: Accodamento…/Fatto/Errore con aria-live.
7. Test reale iPhone 13 Pro Max e desktop Windows a ogni merge design: tap, scroll orizzontale assente, leggibilità a braccio.

## Gate
CONDIZIONATO: identità cartoon e chiarezza flusso PASS; mobile/accessibilità FAIL finché touch <44px, testi 11–12px operativi e contrasto viola restano. Nessun blocco critico di navigazione trovato da analisi statica/live headers; verifica visiva interattiva completa richiede browser live con login Mirko.
