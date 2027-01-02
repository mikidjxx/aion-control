import test from 'node:test';
import assert from 'node:assert';
import fs from 'node:fs';
const html=fs.readFileSync(new URL('../public/index.html',import.meta.url),'utf8');
test('sezione Google Flow dentro AION',()=>{
  assert.match(html,/flow:flowPage/);
  assert.match(html,/Google Flow dentro AION/);
  assert.match(html,/data-flow-copy/);
  assert.match(html,/data-flow-qa/);
  assert.match(html,/Importa la clip in AION/);
  assert.match(html,/exactly one megalodon/);
  assert.match(html,/data:image\/jpeg;base64,/);
});
