# Google Flow dentro AION (#flow) — staging, nessun merge senza approvazione Mirko
- Sezione #flow nel sito: nav laterale "Google Flow", route flow:flowPage.
- 5 shot hero ordine valore: morso, ruggito, slam, face-off, vittoria. Veo Lite 8s 720p, circa 5/giorno gratis, evita 15:00-18:00.
- Ogni card: keyframe scaricabile (public/flow/*.jpg 720x1280), prompt inglese copiabile con vincoli identità (Aion sx 2,6m 1 dente oro cravatta gazzelle; rivale dx 4,2m solo occhio destro rosso; esattamente 1 megalodonte; no testo/extra; 1 camera move), link Apri Google Flow (login manuale Mirko), checkbox clip fatta salvata su dispositivo.
- QA checklist 8 punti salvata su dispositivo + pulsante Importa la clip in AION (#import, scopo Pubblicazione, pacchetto in Pubblica).
- Niente API, niente scraping, niente carta, niente credenziali: se Flow chiede pagamento stop.
- File staging: public/index.html patchata da copia fix-pubblica (main PR474), public/flow/ 4 keyframe jpg ~270KB, build-flow.py riproducibile, gate.json, tests da aggiungere in PR.
- Gate PASS: syntax script OK, route/nav/QA/import/identità presenti. Gap: non deployato, merge raggruppato con approvazione Mirko; generazione resta manuale in Flow per regole Google.
