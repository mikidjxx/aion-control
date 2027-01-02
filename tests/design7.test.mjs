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
