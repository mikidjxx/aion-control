# Agente 2 — Parallasse pattern/layout applicata e tabella corretta

## Misura reale (proof camera09 v2, 540x960, phase correlation per banda)
- Shot2 truck: tutte le bande **-35px** (540) — differenziale 2px.
- Shot3 push: **+53px** tutte — differenziale 0px.
- Shot5 push: **+4px** — differenziale 1px. Shot6 arco: **+6px** — differenziale 3px.
- Shot4/7 pan: fondo -27/-31px, bande soggetto/pinna ~0 (tracking), differenziale 28/55px da soggetti in movimento, non da strati.
- Shot1/8 dolly: phase correlation inaffidabile con cambio scala (peak bassi, valori alias +160px): non usati come misura.
- Conclusione: il proof esistente è plate piatta pan/zoom, la parallasse differenziale 1/Z **non è implementata** nei frame attuali.

## Errori corretti nella tabella v2
- Foreground y=-15 **dietro camera** in shot 2,3,5,6,7: v1 usava distanza assoluta e shift fino a -2489px; v2 distanza firmata, visibile=false, ancorare ai bordi o rimuovere.
- Shot4 pan reale **71.6 gradi in 1.6s** (target troppo vicino): shift v1 -933px non applicabile, spec camera da correggere. Pan = rotazione, shift uguale per tutti gli strati, differenziale 0.
- Shot6 arco con ri-mira: v1 shift assoluti senza ancoraggio soggetto; v2 shift relativo = -dx_cam*f_px*(1/Z-1/Z_soggetto).
- In layout va applicato lo shift **relativo al soggetto**, non l'assoluto (altrimenti slitta tutto il frame).
- Frame Agente1: box rivale x1=777 oltre il frame 720 (crop bordo destro), megalodonte assente nel frame shot2.

## Applicazione (shot2 truck 1.2m, frame Agente1 720x1280)
Shift relativi applicati con warp continuo per riga, soggetti ancorati:
cielo +104.8px, vulcano +88.9, tribune +66.8, pubblico +62.9, fossato +56.4, piattaforma -1.6, foreground escluso (dietro camera).
Proof prima/dopo senza testo: `aion-agente2-parallasse-prima-dopo.png`.

## Gate
Gate camera eseguito sul frame dopo: **1/1 PASS, exit 0** (asse Aion sx/rivale dx, scala 1.569 entro tolleranza 15% di 1.615, nessun testo, fg 0.06). Warning in manifest: rivale croppato a destra, megalodonte assente.

## Nel merge raggruppato
- `aion-agente2-pattern-layout-arena-v2.json` (tabella corretta + misure)
- `aion-agente2-parallasse-applicata.py` (misura + warp + gate, riproducibile)
- `aion-agente2-parallasse-prima-dopo.png`, `aion-agente2-parallasse-frame-dopo.png`
- `aion-agente2-parallasse-manifest.json`, `aion-agente2-parallasse-gate-report.json`, questo report
- Da correggere in spec camera: target shot4 (pan 71.6 gradi) prima del render.

## Gap onesto
Warp su frame piatto dimostra gli offset, non è parallasse 3D vera: bande interpolate sheirano il suolo e il fondo dietro i soggetti è fill specchiato. La parallasse vera richiede strati separati in Godot/Blender o plate per strato; i frame attuali restano 2.5D piatti, lontani dal film-3D.
