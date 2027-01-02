import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import {database} from "./helpers/d1.mjs";
import {SITE_FLOW,siteGuide,controlSnapshot,registerImport} from "../src/control-panel.mjs";

const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
const script=html.match(/<script>([\s\S]*)<\/script>/)[1];

test("il percorso del sito è quattro passi chiari, in ordine",()=>{
 assert.deepEqual(SITE_FLOW.map(f=>[f.n,f.name]),
  [[1,"Crea video"],[2,"Importa"],[3,"Pubblica"],[4,"Libreria e statistiche"]]);
 assert.deepEqual(SITE_FLOW.map(f=>f.page),["engine","import","publish","library"]);
 for(const f of SITE_FLOW){assert.ok(f.does.length>10);assert.ok(f.cta.length>3)}
});

test("la checklist dice la verità: niente YouTube o Buffer finti",()=>{
 const none=siteGuide({},{imports:[],queue:[],engineJobs:[]});
 const byId=Object.fromEntries(none.checklist.map(c=>[c.id,c]));
 assert.equal(byId.engine.state,"done");
 assert.equal(byId["youtube-direct"].state,"todo");
 assert.match(byId["youtube-direct"].detail,/YT_CLIENT_ID/);
 assert.match(byId["youtube-direct"].detail,/non parte/);
 assert.equal(byId.buffer.state,"todo");
 assert.equal(byId.channels.state,"todo");
 assert.ok(none.channels.every(c=>c.connected===false));
 assert.equal(none.nextStep.page,"engine");
 assert.equal(none.counts.published,0);

 const yt=siteGuide({YT_CLIENT_ID:"a",YT_CLIENT_SECRET:"b",YT_REFRESH_TOKEN:"c"},
  {imports:[{id:1}],queue:[{state:"sent"},{state:"sent_to_buffer"}],engineJobs:[{id:1}]});
 const ytById=Object.fromEntries(yt.checklist.map(c=>[c.id,c]));
 assert.equal(ytById["youtube-direct"].state,"done");
 assert.equal(yt.channels.find(c=>c.id==="youtube").connected,true);
 // Inviato a Buffer non è "pubblicato": conta solo la conferma del canale.
 assert.equal(yt.counts.published,1);
 assert.equal(yt.counts.waiting,1);

 const buffer=siteGuide({BUFFER_API_KEY:"k"},{imports:[{id:1}],queue:[],engineJobs:[]});
 const bufById=Object.fromEntries(buffer.checklist.map(c=>[c.id,c]));
 // La chiave presente non basta a dire "canale collegato": si verifica al primo invio.
 assert.equal(bufById.buffer.state,"info");
 assert.match(bufById.buffer.detail,/verificano al primo invio/);
 assert.equal(bufById["youtube-direct"].state,"todo");
});

test("lo snapshot del pannello porta guida, checklist e conteggi veri",async()=>{
 const db=database();
 await registerImport(db,{source:"muse",title:"Gara",url:"https://example.com/g.mp4",
  purpose:"publish",channels:["youtube"],env:{}},1000);
 const snap=await controlSnapshot({DB:db},2000);
 assert.equal(snap.guide.flow.length,4);
 assert.equal(snap.guide.counts.imports,1);
 assert.equal(snap.guide.counts.published,0);
 assert.equal(snap.guide.checklist.find(c=>c.id==="youtube-direct").state,"todo");
 // C'è un video ma nessun canale: il prossimo passo è Pubblica/collega.
 assert.equal(snap.guide.nextStep.page,"publish");
});

test("navigazione chiara: nomi semplici, passi numerati, barra mobile",()=>{
 assert.doesNotThrow(()=>new vm.Script(script));
 for(const label of ["Inizia qui","1 · Crea video","2 · Importa","3 · Pubblica",
  "4 · Libreria e statistiche","Studio","Crescita","Canali e statistiche","Altri strumenti","Zero spese extra","Il tuo studio"])
  assert.ok(html.includes(label),label);
 assert.ok(html.includes('id="flowbar"'));
 assert.match(html,/#flowbar\{display:grid/);
 assert.match(html,/min-height:48px/); // tocchi grandi nel menu
 assert.ok(!html.includes("Import center"),"niente inglese inutile");
 assert.match(script,/let page='panel'/);
 assert.match(script,/page=Object\.hasOwn\(pages,k\)\?k:'panel'/);
 // Le vecchie pagine restano raggiungibili: nessuna funzione rimossa.
 for(const page of ["control","home","activity","agents","archive","channels","raptor","music","pulse","manager","log"])
  assert.ok(script.includes("'"+page+"'"),page);
});

test("ogni pagina del percorso spiega il passo e il prossimo",()=>{
 for(const text of ["Cosa vuoi fare adesso?","Prossimo passo per te",
  "Controllo rapido: cosa è pronto e cosa manca","niente collegamenti finti",
  "Importa il video sul sito","Per cosa lo carichiamo?","Carica il video sul sito",
  "Crea il video","Impostazioni avanzate","Pronti a uscire, Mirko?",
  "solo quando il canale conferma","Libreria e statistiche",
  "Guarda le statistiche dei canali","Un attimo…"])
  assert.ok(html.includes(text),text);
 // Le funzioni di prima ci sono ancora: upload a pezzi, scopo, hashtag, coda, motore.
 for(const keep of ["data-publish","data-resume","purpose-filter","socialFields()",
  "uploadVideoFile","engine-form","import-form","import-url-form","data-combo"])
  assert.ok(html.includes(keep),keep);
});
