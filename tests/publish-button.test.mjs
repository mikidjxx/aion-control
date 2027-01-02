import test from 'node:test';import assert from 'node:assert';import {readFileSync} from 'node:fs';
const h=readFileSync(new URL('../public/index.html',import.meta.url),'utf8');
test('publish handler before if(!d) with feedback guard manual package',()=>{
 const pub=h.indexOf("const pub=e.target.closest('[data-publish]')");
 assert.ok(pub>0 && pub<h.indexOf('if(!d)return',pub));
 for(const s of ['Accodamento…','pub.disabled=true','cp?.imports','Dati non ancora pronti','connect_channel','pacchetto manuale copiato',"location.hash='#publish'",'Pubblicazione non accodata'])assert.ok(h.includes(s),s);
 assert.equal((h.match(/data-publish/g)||[]).length>=4,true);
});
