// Turns the result of site-audit.cjs into an Italian report (HTML and PDF).
// Usage: node scripts/site-report.cjs result.json report "Site name" ["note shown under the title"]
// A person reads the pages and the report before it goes to anyone.
const {chromium}=require("playwright"),fs=require("node:fs");
const [input,out,name,note=""]=process.argv.slice(2),data=JSON.parse(fs.readFileSync(input,"utf8"));
const E=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[c]);
// id: [problem, who meets it, what to do, WCAG 2.1 criterion, priority]
const RULES={
 "image-alt":["Immagini senza descrizione","Chi non vede le immagini non sa cosa mostrano.","Scrivere in alt cosa mostra l'immagine. Se è solo decorativa, lasciare alt vuoto.","1.1.1",1],
 "button-name":["Pulsanti senza nome","Un lettore di schermo dice solo \"pulsante\".","Aggiungere un testo o un aria-label che dica cosa fa.","4.1.2",1],
 "link-name":["Link senza nome","Un lettore di schermo dice solo \"link\".","Aggiungere un testo o un aria-label che dica dove porta.","2.4.4",1],
 "select-name":["Elenchi a scelta senza etichetta","Chi usa un lettore di schermo non sa cosa sta scegliendo.","Collegare una label all'elenco.","4.1.2",1],
 "label":["Campi senza etichetta","Chi usa un lettore di schermo non sa cosa scrivere.","Collegare una label a ogni campo.","4.1.2",1],
 "color-contrast":["Testo poco leggibile per contrasto","Chi vede poco, o guarda il telefono al sole, fatica a leggere.","Scurire il testo o schiarire lo sfondo fino a un rapporto di almeno 4,5 a 1 (3 a 1 per i testi grandi).","1.4.3",2],
 "document-title":["Titolo della pagina mancante","Chi ha molte schede aperte o usa un lettore di schermo non riconosce la pagina.","Scrivere un title con il nome della pagina e del sito.","2.4.2",2],
 "html-has-lang":["Lingua della pagina non indicata","Il lettore di schermo può usare la pronuncia sbagliata.","Aggiungere lang=\"it\" al tag html.","3.1.1",2],
 "meta-viewport":["Ingrandimento bloccato sul telefono","Chi vede poco non può ingrandire la pagina.","Togliere user-scalable=no e maximum-scale dal meta viewport.","1.4.4",2],
 mouse:["Comandi che funzionano solo con il mouse","Chi usa la tastiera non può attivarli.","Usare un vero button al posto del div cliccabile.","2.1.1",1],
 focus:["Non si vede dove si trova la tastiera","Chi si sposta con il tasto Tab perde il punto della pagina.","Togliere outline: none e mostrare un bordo evidente sull'elemento attivo.","2.4.7",1],
 reflow:["La pagina non si adatta agli schermi stretti","Su telefono, o con ingrandimento al 400%, bisogna scorrere di lato.","Usare larghezze flessibili al posto di quelle fisse.","1.4.10",2]
};
const found=new Map(),add=(id,page,count,sample)=>{const f=found.get(id)??{id,count:0,pages:new Set(),sample};f.count+=count;f.pages.add(page);found.set(id,f)};
let doubts=0;
for(const [i,p] of data.pages.entries()){
 if(p.error)continue;
 for(const v of p.axe.violations)add(v.id,i+1,v.count,v.samples[0]);
 if(p.mouseOnly.length)add("mouse",i+1,p.mouseOnly.length,p.mouseOnly[0]);
 const blind=p.keyboard.filter(k=>!k.visible);if(blind.length)add("focus",i+1,blind.length,blind[0].html);
 if(p.width320>330)add("reflow",i+1,1,"Larghezza richiesta: "+p.width320+" pixel su uno schermo di 320");
 doubts+=p.axe.review.reduce((n,r)=>n+r.count,0);
}
const missing=[...found.keys()].filter(id=>!RULES[id]);
if(missing.length)throw Error("Add an Italian text before making the report: "+missing.join(", "));
const rows=[...found.values()].sort((a,b)=>RULES[a.id][4]-RULES[b.id][4]||b.count-a.count),total=rows.reduce((n,r)=>n+r.count,0);
const read=data.pages.filter(p=>!p.error),failed=data.pages.filter(p=>p.error),day=new Date(data.checkedAt).toLocaleDateString("it-IT",{day:"numeric",month:"long",year:"numeric",timeZone:"Europe/Rome"});
if(!read.length)throw Error("No page could be read: there is nothing to report");
const group=k=>rows.filter(r=>RULES[r.id][4]===k);
const items=k=>group(k).map(r=>{const [title,who,fix,criterion]=RULES[r.id];return `<section class="item"><h3>${title}<span>${r.count}</span></h3><p>${who}</p><p><b>Come correggere.</b> ${fix}</p><pre>${E(r.sample)}</pre><small>Criterio WCAG ${criterion} · ${r.pages.size===1?"Pagina":"Pagine"} ${[...r.pages].join(", ")}</small></section>`}).join("");
const html=`<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Controllo di accessibilità · ${E(name)}</title><style>
@page{size:A4;margin:18mm 17mm}*{box-sizing:border-box}body{font:11pt/1.5 "Liberation Sans",Arial,sans-serif;color:#1c2430;margin:0}
h1{font-size:25pt;line-height:1.15;margin:0 0 4mm}h2{font-size:15pt;margin:9mm 0 3mm;break-after:avoid}h3{font-size:12pt;margin:0 0 1.5mm;display:flex;justify-content:space-between;gap:6mm}p{margin:0 0 2mm}
.note{border:1px solid #8a5a00;color:#6b4600;padding:3mm 4mm;margin:0 0 5mm}.sum{font-size:13pt}img{width:100%;max-height:95mm;object-fit:cover;object-position:top;border:1px solid #c5ccd6;margin:3mm 0 1mm}
.item{border-top:1px solid #c5ccd6;padding:4mm 0 3mm;break-inside:avoid}.item span{white-space:nowrap}pre{font:9pt/1.4 "Liberation Mono",monospace;background:#f1f3f6;padding:2mm 3mm;margin:0 0 2mm;white-space:pre-wrap;overflow-wrap:anywhere}small{color:#4c5868;font-size:9.5pt}li{margin-bottom:1mm}</style></head><body>
<h1>Controllo di accessibilità<br>${E(name)}</h1>${note?`<p class="note">${E(note)}</p>`:""}
<p class="sum">${rows.length?`Abbiamo trovato <b>${total} ${total===1?"elemento":"elementi"} da correggere</b>, di ${rows.length} ${rows.length===1?"tipo":"tipi"}. ${group(1).length?`I primi ${group(1).length} tipi impediscono ad alcune persone di usare la pagina: conviene partire da lì.`:""}`:"Le prove automatiche non hanno trovato problemi."}</p>
<p>${read.length===1?"Pagina esaminata":"Pagine esaminate"} il ${day}:</p><ol>${read.map(p=>`<li value="${data.pages.indexOf(p)+1}">${E(p.url)}</li>`).join("")}</ol>
${failed.length?`<p>Non esaminate perché non si sono aperte: ${failed.map(p=>E(p.url)).join(", ")}.</p>`:""}
${read[0]?.shot?`<img alt="Schermata della prima pagina esaminata" src="data:image/png;base64,${fs.readFileSync(read[0].shot).toString("base64")}">`:""}
${group(1).length?`<h2>Da correggere per primi</h2>${items(1)}`:""}${group(2).length?`<h2>Da correggere subito dopo</h2>${items(2)}`:""}
<h2>Come è stato fatto il controllo</h2><p>Ogni pagina è stata aperta in un browser e confrontata con le regole WCAG 2.1, livelli A e AA. Abbiamo poi percorso la pagina con il solo tasto Tab e l'abbiamo ristretta a 320 pixel.</p>
<h2>Cosa non dimostra</h2><p>Le prove automatiche trovano solo una parte dei problemi. Questo rapporto non è una certificazione, una dichiarazione di conformità o un parere legale.${doubts?` Restano ${doubts} elementi che lo strumento non sa giudicare e che vanno guardati a mano.`:""}</p>
</body></html>`;
(async()=>{fs.writeFileSync(out+".html",html);const b=await chromium.launch(),t=await b.newPage();await t.setContent(html);await t.pdf({path:out+".pdf",preferCSSPageSize:true,printBackground:true,tagged:true});await b.close();console.log(out+".pdf",total,rows.map(r=>r.id+":"+r.count).join(" "))})();
