import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
const script=html.match(/<script>([\s\S]*)<\/script>/)[1];

test("menu essenziale: percorso + motore live, resto ripiegato",()=>{
 assert.doesNotThrow(()=>new vm.Script(script));
 assert.match(script,/\['panel','⌂','Inizia qui'\],\['engine','1','Crea video'\],\['import','2','Importa'\],\['publish','3','Pubblica'\],\['library','4','Libreria'\],\['engine-live','●','Motore live'\]/);
 // Nel menu restano solo 4 strumenti secondari; le vecchie voci inutili sono fuori dal menu.
 assert.match(script,/\['channels','Canali e statistiche'\]/); assert.match(script,/\['pulse','Cervelli e GPU'\]/);
 for(const gone of ["'control','home','activity','agents','archive'","'channels','raptor','music','pulse','manager','log'"])
  assert.ok(!script.includes(gone),gone);
 // Le route vecchie non sono rotte: le pagine esistono ancora.
 for(const page of ["control","home","activity","agents","archive","channels","raptor","music","pulse","manager","log","design"])
  assert.ok(script.includes("'"+page+"'"),page);
});

test("pubblica è una cabina utile: video, caption, canali, coda, GPU",()=>{
 for(const text of ["CABINA DI PUBBLICAZIONE","Pronti a uscire, Mirko?","video pronti","canali collegati",
  "Canali: stato vero, niente finte","Video pronti da pubblicare","Cerca un video",
  "Copia hashtag","Coda e programmazione","Checklist prima di pubblicare",
  "Dichiarazione IA","Potenza GPU gratuita","Wan su ZeroGPU","Pool Kaggle familiare","Lightning AI","Saturn Cloud","Inferless/Baseten","Groq + OpenRouter free","Cloudflare Workers AI","Gemini free","Anyscale burst","Totale onesto","Gap 7,06 h/giorno",
  "Ultimi episodi sul sito","In pausa per tua scelta"])
  assert.ok(html.includes(text),text);
 for(const hook of ["data-copy-video","data-copy-tags","pub-q","pub-filter","captionOf","platformCards","readyVideoCards","gpuPanel"])
  assert.ok(script.includes(hook),hook);
 // Niente finte pubblicazioni e niente segreti YouTube toccati.
 assert.ok(html.includes("Upload sempre manuale tuo"))
 assert.ok(html.includes("Copia pacchetto completo"))
 assert.ok(html.includes("channelComputers"));
 assert.ok(!/YT_CLIENT_SECRET\s*=/.test(script));
 assert.ok(!html.includes("Oracle ARM"),"Oracle escluso da Mirko");
});
