import test from 'node:test';
import assert from 'node:assert';
import fs from 'node:fs';
const html = fs.readFileSync(new URL('../public/index.html', import.meta.url), 'utf8');

test('Crea video: esempio riempie il textarea e vince sul testo vecchio', () => {
  assert.match(html, /describePreviewCall\(\{text:ex\}\)/);
  assert.match(html, /extra\.text\?\?\$\('describe-text'\)/);
  assert.match(html, /if\(t\)\{t\.value=ex/);
});
test('Crea video: stile letto e persistito, contatore vivo', () => {
  assert.match(html, /\$\('describe-style'\)\?\.value/);
  assert.match(html, /overrides\.style==='benchmark'/);
  assert.match(html, /id="describe-count"/);
});
test('Crea video: feedback busy e anti doppio invio', () => {
  assert.match(html, /Sto preparando il piano/);
  assert.match(html, /eng\.dataset\.busy/);
  assert.match(html, /Rimetto in coda/);
  assert.match(html, /if\(describeState\.busy\)return/);
});
test('Crea video: render crash-proof su job e params malformati', () => {
  assert.match(html, /j\.params\?\.title/);
  assert.match(html, /Array\.isArray\(e\?\.parameters\)/);
  assert.match(html, /Array\.isArray\(p\.default\)/);
});
