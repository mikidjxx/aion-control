import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const html=readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
test("Design-7: dark navy, sidebar studio, hero, integrazioni, niente Quandela",()=>{
 for(const s of ["Design-7","#0a0a13","AION CONTROL","Zero spese extra","Il tuo studio","Le tue serie","Stato operativo","Cervelli e GPU","Integrazioni recenti","LTX-2.5 ZeroGPU","Google Flow / Vids","qBraid","Cockpit di Mirko"])
  assert.ok(html.includes(s),s);
 assert.ok(!/quandela/i.test(html),"Quandela rimosso non ricompare");
 assert.match(html,/const studio=\[\['panel','Inizia qui'\],\['engine','Crea video'\],\['engine-live','Motore live'\]/);
});
test("Mascotte AION benchmark film-3D sostituisce squaletto SVG",()=>{
 for(const s of ["Mascotte AION benchmark film-3D","AION_MASCOT_SRC='data:image/webp;base64,","AION_HEAD_SRC='data:image/webp;base64,","brand-mascot","squalo-leone in smoking con cravatta a gazzelle"])
  assert.ok(html.includes(s),s);
 assert.ok(!html.includes("Il pupino AION"),"vecchio SVG rimosso");
 assert.ok(!html.includes("Lumo, lo spirito di lanterna"),"vecchio avatar rimosso");
});
test("Design-7 schermate 2-7 fedeli foto Mirko con copertine benchmark",()=>{
 for(const s of ["Piano del video","Anteprima del piano (stile)","Scene (","Stato del lavoro","Runner e risorse","Memoria riutilizzata","Importa un video","Caption e hashtag","Salva nella libreria","Video da approvare","Approva e accoda","Cerca nella libreria","Memoria del motore","Canali e statistiche","Ultimi ","Connessioni e sincronizzazione","COVER_ORBIT","Copertina benchmark AION","@AION-STUDIO-i7z","@aionstudio2026"])
  assert.ok(html.includes(s),s);
 assert.ok(!html.includes("@aionstudio'"),"handle mock foto non copiato");
 assert.ok(!/quandela/i.test(html));
});
test("Fix foto Mirko: niente placeholder/Buffer in statistiche, copertine reali, player proporzionato",()=>{
 for(const s of ["videoThumb","coverIdx","chip-row examples","live-stage vertical","Snapshot pubblico 1 gen 2027","Pacchetti pronti da caricare","Fix foto Mirko"])
  assert.ok(html.includes(s),s);
 assert.ok(!html.includes('<div class="d7-thumb">🐹🚀</div>'));
 assert.ok(!html.includes("quando Buffer la fornisce"));
 assert.ok(!html.includes("x.slice(0,42)"));
});
