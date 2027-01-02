import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import {CHANNELS_PANEL} from "../src/control-panel.mjs";
import {generatePublishMetadata,metadataReady} from "../src/publish-metadata.mjs";

const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
const script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const redirects=fs.readFileSync(new URL("../public/_redirects",import.meta.url),"utf8");

test("canali veri: handle YouTube/TikTok ovunque, Instagram non inventato",()=>{
 const yt=CHANNELS_PANEL.find(c=>c.id==="youtube"),tt=CHANNELS_PANEL.find(c=>c.id==="tiktok"),ig=CHANNELS_PANEL.find(c=>c.id==="instagram");
 assert.equal(yt.handle,"@AION-STUDIO-i7z");
 assert.equal(yt.url,"https://www.youtube.com/@AION-STUDIO-i7z");
 assert.equal(yt.uploadUrl,"https://www.youtube.com/upload");
 assert.equal(tt.handle,"@aionstudio2026");
 assert.equal(tt.url,"https://www.tiktok.com/@aionstudio2026");
 assert.equal(tt.uploadUrl,"https://www.tiktok.com/upload");
 assert.equal(ig.handle,"");
 for(const s of ["@AION-STUDIO-i7z","@aionstudio2026","Carica a mano su YouTube","Carica a mano su TikTok","channelLinks","realChannelsPanel"])
  assert.ok(html.includes(s),s);
 const m=generatePublishMetadata({id:1,title:"Astronauta pianeta",filename:"orbit.mp4"});
 assert.equal(m.platforms.youtube.handle,"@AION-STUDIO-i7z");
 assert.equal(m.platforms.tiktok.handle,"@aionstudio2026");
 assert.equal(m.platforms.instagram.handle,"");
 assert.ok(metadataReady(m));
});

test("niente live finti: computerini onesti, cervelli/GPU con stato vero",()=>{
 assert.doesNotThrow(()=>new vm.Script(script));
 assert.ok(!script.includes("active?72:waiting?35"),"niente percentuali inventate");
 assert.ok(html.includes("LIVE solo quando un invio è davvero in corso"));
 for(const s of ["brainPanel","Groq","OpenRouter","Hugging Face","Kaggle","Monitor da collegare","Stato non letto","Cervelli e GPU"])
  assert.ok(html.includes(s),s);
 // Il menu rende raggiungibili cervelli/GPU, studio, raptor e musica.
 assert.ok(script.includes("['pulse','Cervelli e GPU']")&&script.includes("['raptor','Chat Raptor']")&&script.includes("['music','Musica']")&&script.includes("['voice','Voce']"));
});

test("pubblica: azione in scheda, pacchetto completo scaricabile, copia onesta",()=>{
 const cards=script.slice(script.indexOf("function readyVideoCards"),script.indexOf("function publishChecklist"));
 assert.ok(cards.includes("Pacchetto pronto da caricare a mano"),"pacchetto manuale dalla scheda Pubblica");
 assert.ok(cards.includes("data-download-package"));
 assert.ok(cards.includes("aria-pressed"));
 for(const s of ["packageText","downloadPackage","Scarica pacchetto .txt","Niente da copiare","HASHTAG TIKTOK","VISIBILITÀ: Pubblico"])
  assert.ok(html.includes(s),s);
 assert.ok(!html.includes("catch{notice(text)}"),"la copia fallita non riversa il testo nell'avviso");
 assert.ok(html.includes("Come si attiva a mano"));
 assert.ok(!html.includes(">Attiva combo a mano</button>"));
});

test("rotte, alias italiani, errori con riprova, mobile e focus",()=>{
 for(const s of ["pubblica:'publish'","gpu:'pulse'","youtube:'channels'","non trovata: ti ho portato a Inizia qui",
  'data-do="retry-data"','data-do="retry-stats"','data-do="retry-live"','aria-live="polite"','data-do="skip"',
  "aria-expanded","@media(max-width:800px)","main{margin-left:0","env(safe-area-inset-bottom)",
  ":focus-visible{outline:3px solid #f59e0b","--muted:#475569","min-height:44px"])
  assert.ok(html.includes(s),s);
 for(const r of ["/pubblica /#publish","/youtube /#channels","/tiktok /#channels","/gpu /#pulse","/motore-live /#engine-live"])
  assert.ok(redirects.includes(r),r);
 // Ogni data-do presente ha un gestore nel click handler.
 const dos=[...new Set([...script.matchAll(/data-do="([a-z-]+)"/g)].map(m=>m[1]))];
 for(const op of dos) assert.ok(script.includes(`op==='${op}'`),`gestore mancante: ${op}`);
 // Ogni pagina dichiarata è renderizzata (music/raptor hanno il loro percorso).
 const pages=script.match(/const pages=\{([^}]+)\}/)[1];
 const keys=[...pages.matchAll(/(?:'([\w-]+)'|(\w+)):/g)].map(m=>m[1]||m[2]);
 const view=script.match(/const view=\(\{([^}]+)\}\)\[page\]/)[1];
 for(const k of keys)
  assert.ok(view.includes(k+":")||view.includes("'"+k+"':")||new RegExp("(^|[,{])"+k+"([,}])").test(view)||["music","raptor"].includes(k),`pagina senza vista: ${k}`);
});
