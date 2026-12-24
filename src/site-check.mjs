// First look at the accessibility of one public page: one read of its HTML, no script run, nothing sent.
// It finds only what the markup shows. Contrast, keyboard use and content added by scripts need the full
// check in a browser (scripts/site-audit.cjs) and a person. A clean result is not a statement of conformity.
export const SITE_SCHEMA="CREATE TABLE IF NOT EXISTS site_checks(url TEXT PRIMARY KEY,title TEXT,findings TEXT NOT NULL,previous INTEGER,truncated INTEGER NOT NULL DEFAULT 0,checked_at INTEGER NOT NULL)";
// id: [problem, who meets it, what to do, WCAG 2.1 criterion]
export const SITE_RULES={
 lang:["Lingua della pagina non indicata","Chi usa un lettore di schermo può sentirla con la pronuncia sbagliata","Aggiungere lang al tag html, per esempio lang=\"it\"","3.1.1"],
 title:["Titolo della pagina mancante","Chi ha molte schede aperte o usa un lettore di schermo","Scrivere un title che dica pagina e nome del sito","2.4.2"],
 zoom:["Ingrandimento bloccato sul telefono","Chi vede poco","Togliere user-scalable=no e maximum-scale sotto 2 dal meta viewport","1.4.4"],
 image:["Immagini senza testo alternativo","Chi non vede le immagini","Descrivere l'immagine in alt, oppure alt vuoto se è decorativa","1.1.1"],
 link:["Link senza nome","Chi usa un lettore di schermo sente solo \"link\"","Aggiungere un testo o un aria-label che dica dove porta","2.4.4"],
 button:["Pulsanti senza nome","Chi usa un lettore di schermo sente solo \"pulsante\"","Aggiungere un testo o un aria-label che dica cosa fa","4.1.2"],
 field:["Campi senza etichetta","Chi usa un lettore di schermo non sa cosa scrivere","Collegare una label al campo; il solo segnaposto non basta","4.1.2"],
 frame:["Riquadri incorporati senza titolo","Chi usa un lettore di schermo non sa cosa contengono","Aggiungere title all'iframe","4.1.2"],
 click:["Elementi cliccabili non raggiungibili da tastiera","Chi non usa il mouse","Usare button o a al posto di div e span con onclick","2.1.1"]
};
// For programs that buy the check: [problem, fix, criterion]
export const SITE_RULES_EN={
 lang:["Page language is not declared","Add lang to the html element","3.1.1"],
 title:["Page has no title","Add a title that names the page and the site","2.4.2"],
 zoom:["Zoom is blocked on phones","Remove user-scalable=no and any maximum-scale below 2","1.4.4"],
 image:["Images without alternative text","Describe the image in alt, or use an empty alt if it is decorative","1.1.1"],
 link:["Links without a name","Add text or an aria-label that says where the link goes","2.4.4"],
 button:["Buttons without a name","Add text or an aria-label that says what the button does","4.1.2"],
 field:["Form fields without a label","Connect a label to the field; a placeholder is not enough","4.1.2"],
 frame:["Embedded frames without a title","Add a title to the iframe","4.1.2"],
 click:["Clickable elements the keyboard cannot reach","Use button or a instead of div and span with onclick","2.1.1"]
};
export function siteUrl(value){
 try{
  const u=new URL(/^https?:\/\//i.test(value)?value:"https://"+value);
  if(u.protocol!=="https:"||u.username||u.password||u.port||!/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(u.hostname)||/\.(?:local|internal|lan|home|localhost)$/i.test(u.hostname))return null;
  const href=u.origin+u.pathname;return href.length<=300?href:null;
 }catch{return null}
}
const attributes=s=>{const a={};for(const m of s.matchAll(/([^\s"'<>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g))a[m[1].toLowerCase()]??=m[2]??m[3]??m[4]??"";return a};
const words=s=>s.replace(/<[^>]*>/g," ").replace(/&nbsp;|&#160;/gi," ").trim();
const hidden=a=>"hidden" in a||a["aria-hidden"]==="true"||/display\s*:\s*none/i.test(a.style??"");
const named=a=>!!(a["aria-label"]?.trim()||a["aria-labelledby"]?.trim()||a.title?.trim());
export function checkMarkup(raw){
 // Comments, scripts and templates are not page content; noscript is seen only without scripts.
 const html=raw.replace(/<!--[\s\S]*?-->/g,"").replace(/<(script|style|template|noscript)\b[^>]*>[\s\S]*?<\/\1\s*>/gi,"");
 const found={},add=(id,sample)=>{const f=found[id]??={id,count:0,samples:[]};f.count++;if(f.samples.length<3)f.samples.push(String(sample).replace(/\s+/g," ").slice(0,140))};
 const tags=[...html.matchAll(/<([a-z][a-z0-9-]*)((?:\s+(?:[^<>"']|"[^"]*"|'[^']*')*)?)\/?>/gi)].map(m=>({name:m[1].toLowerCase(),a:attributes(m[2]),at:m.index,end:m.index+m[0].length,text:m[0]}));
 const first=name=>tags.find(t=>t.name===name);
 const inner=t=>{const close=html.slice(t.end).search(new RegExp("</"+t.name+"\\s*>","i"));return close<0?"":html.slice(t.end,t.end+close)};
 const content=s=>!!words(s)||[...s.matchAll(/<(?:img|svg|[a-z]+)\b([^>]*)>/gi)].some(m=>{const a=attributes(m[1]);return a.alt?.trim()||a["aria-label"]?.trim()})||/<title\b[^>]*>\s*[^<\s]/i.test(s);
 const root=first("html");
 if(!root?.a.lang?.trim())add("lang",root?.text??"<html>");
 // An svg can carry its own title: only the one in the head names the page.
 const head=html.slice(0,Math.max(0,html.search(/<body\b|<\/head/i)))||html,title=words(head.match(/<title\b[^>]*>([\s\S]*?)<\/title\s*>/i)?.[1]??"");
 if(!title)add("title","<title>");
 const labels=new Set(tags.filter(t=>t.name==="label"&&t.a.for).map(t=>t.a.for));
 const wraps=tags.filter(t=>t.name==="label").map(t=>[t.at,t.end+inner(t).length]);
 for(const t of tags){
  const a=t.a;if(hidden(a))continue;
  if(t.name==="meta"&&a.name?.toLowerCase()==="viewport"){const max=Number(/maximum-scale\s*=\s*([\d.]+)/i.exec(a.content??"")?.[1]??9);if(max<2||/user-scalable\s*=\s*(?:no|0)\b/i.test(a.content??""))add("zoom",t.text)}
  else if(t.name==="img"){if(!("alt" in a)&&!named(a)&&!/^(?:presentation|none)$/.test(a.role??""))add("image",t.text)}
  else if(t.name==="a"){if("href" in a&&!named(a)&&!content(inner(t)))add("link",t.text)}
  else if(t.name==="button"){if(!named(a)&&!content(inner(t)))add("button",t.text)}
  else if(t.name==="iframe"){if(!named(a))add("frame",t.text)}
  else if(["input","select","textarea"].includes(t.name)){
   const type=(a.type??"text").toLowerCase();
   if(t.name==="input"&&["hidden","submit","reset"].includes(type))continue;
   if(t.name==="input"&&type==="button"){if(!a.value?.trim()&&!named(a))add("button",t.text);continue}
   if(t.name==="input"&&type==="image"){if(!a.alt?.trim()&&!named(a))add("image",t.text);continue}
   if(!named(a)&&!labels.has(a.id)&&!wraps.some(([from,to])=>t.at>from&&t.at<to))add("field",t.text);
  }
  else if(["div","span","li","img"].includes(t.name)&&a.onclick&&!(Number.parseInt(a.tabindex,10)>=0))add("click",t.text);
 }
 // A page drawn by scripts shows almost nothing here: say so instead of calling it clean.
 return {title:title.slice(0,160),findings:Object.keys(SITE_RULES).flatMap(id=>found[id]??[]),readable:words(html.replace(/^[\s\S]*<body\b[^>]*>/i,"")).length>=200};
}
export async function readSite(url,fetcher=fetch,max=600000){
 let target=url;
 for(let hop=0;hop<4;hop++){
  const r=await fetcher(target,{redirect:"manual",headers:{Accept:"text/html","User-Agent":"AION-Control/1.0 (accessibility check requested by a person)"},signal:AbortSignal.timeout(10000)});
  if([301,302,303,307,308].includes(r.status)){target=siteUrl(new URL(r.headers.get("location")??"",target).href);if(!target)return {error:"redirect"};continue}
  if(!r.ok)return {error:r.status===401||r.status===403?"refused":"unavailable"};
  if(!/html/i.test(r.headers.get("content-type")??""))return {error:"not_html"};
  const reader=r.body.getReader(),chunks=[];let size=0;
  for(;;){const {done,value}=await reader.read();if(done)break;chunks.push(value);size+=value.length;if(size>=max){await reader.cancel();break}}
  return {raw:await new Blob(chunks).text(),truncated:size>=max};
 }
 return {error:"redirect"};
}
const rows=async db=>((await db.prepare("SELECT url,title,findings,previous,truncated,checked_at FROM site_checks ORDER BY checked_at DESC LIMIT 20").all()).results??[]).map(r=>({...r,truncated:!!r.truncated,...JSON.parse(r.findings)}));
export async function siteChecks(db){
 try{return await rows(db)}catch(e){if(/no such table/i.test(String(e?.message)))return [];throw e}
}
export async function checkSite(db,value,{fetcher=fetch,now=Date.now()}={}){
 const url=siteUrl(String(value??"").trim());if(!url)return {error:"invalid_url"};
 let page;try{page=await readSite(url,fetcher)}catch{return {error:"unavailable"}}
 if(page.error)return {error:page.error};
 const {title,findings,readable}=checkMarkup(page.raw),total=findings.reduce((n,f)=>n+f.count,0);
 await db.prepare(SITE_SCHEMA).run();
 // The count of the check before this one shows the customer what was fixed.
 await db.prepare("INSERT INTO site_checks(url,title,findings,previous,truncated,checked_at) VALUES(?,?,?,NULL,?,?) ON CONFLICT(url) DO UPDATE SET previous=json_extract(site_checks.findings,'$.total'),title=excluded.title,findings=excluded.findings,truncated=excluded.truncated,checked_at=excluded.checked_at")
  .bind(url,title,JSON.stringify({total,readable,findings}),page.truncated?1:0,now).run();
 return {url};
}
