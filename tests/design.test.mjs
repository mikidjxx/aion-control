import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const html = fs.readFileSync(new URL("../public/index.html", import.meta.url), "utf8");

test("sezione #design: routing, nav e pagina presenti", () => {
  assert.match(html, /design:'Disegna'/);
  assert.match(html, /function designPage\(\)/);
  assert.match(html, /design:designPage/);
  // Menu essenziale: Disegna sta in «Altri strumenti», non nel percorso principale.
  assert.match(html, /\['design','channels','control','log'\]\.map\(nav\)/);
  // La barra mobile resta a 5 tab: engine-live escluso.
  assert.match(html, /k!=='engine-live'/);
  // Contenuti in italiano semplice: tre strumenti + autonomia.
  for (const t of ["Design Studio", "Photo Lab", "Drafting", "Episodio da una frase", "Livello 2"])
    assert.ok(html.includes(t), t);
});
