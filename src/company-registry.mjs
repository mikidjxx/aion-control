// Answers "which company is this?" only from official public registers, and only when they prove it.
// No model output is used. An item without proof stays unanswered.
const legal=new Set("SA SAS SASU SARL EURL SCRL SCA SNC SE AG KG GMBH MBH LTD LIMITED INC INCORPORATED CORP CORPORATION CO COMPANY LLC LLP LP PLC SPA SRL BV NV AB AS ASA APS OY OYJ PTY SL SLU KK".split(" "));
export const norm=s=>String(s??"").normalize("NFKD").replace(/\p{M}/gu,"").normalize("NFKC").toUpperCase().replace(/\./g,"").replace(/[^\p{L}\p{N}]+/gu," ").trim();
export function core(name){
 const words=norm(name).replace(/株式会社|有限会社|주식회사|㈜/g," ").split(/\s+/).filter(Boolean),kept=words.filter(w=>!legal.has(w));
 return (kept.length?kept:words).join(" ");
}
const agent={"User-Agent":"AION-Control/1.0 registry lookup"};
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function read(url,fetcher,limit=2500000,waited=false){
 const r=await fetcher(url,{redirect:"manual",headers:agent,signal:AbortSignal.timeout(12000)});
 if(r.status===429&&!waited){
  // One more try, after the wait the register asks for. Longer waits go back to the queue.
  const seconds=Number(r.headers.get("retry-after")??2);
  if(seconds>=0&&seconds<=10){await pause(seconds*1000+250);return read(url,fetcher,limit,true)}
 }
 if(!r.ok)throw Error("HTTP "+r.status);
 const bytes=await r.arrayBuffer();
 if(bytes.byteLength>limit)throw Error("oversize");
 const charset=/charset=["']?([\w-]+)/i.exec(r.headers.get("content-type")??"")?.[1]??"utf-8";
 try{return new TextDecoder(charset).decode(bytes)}catch{return new TextDecoder().decode(bytes)}
}
const gleif="https://api.gleif.org/api/v1/lei-records";
const names=e=>[e?.legalName,...(e?.otherNames??[]),...(e?.transliteratedOtherNames??[])].map(n=>n?.name).filter(Boolean);
export function matchLei(input,records){
 const wanted=core(input.name);
 // One word without a country says too little about which company it is.
 if(!wanted||!input.market&&wanted.split(" ").length<2)return null;
 const found=records.filter(r=>{
  const e=r?.attributes?.entity;
  return /^[A-Z0-9]{20}$/.test(r?.id)&&e?.category!=="FUND"&&(!input.market||e?.legalAddress?.country===input.market)&&names(e).some(n=>core(n)===wanted);
 });
 return found.length===1?found[0]:null;
}
async function byLei(input,fetcher){
 const url=gleif+"?filter%5Bfulltext%5D="+encodeURIComponent(core(input.name))+(input.market?"&filter%5Bentity.legalAddress.country%5D="+input.market:"")+"&page%5Bsize%5D=20";
 const r=matchLei(input,JSON.parse(await read(url,fetcher)).data??[]);
 return r&&{outcome:"IDENTIFIED",answer:{lei:r.id},evidence:{url:gleif+"/"+r.id},source:"GLEIF",proof:"Stesso nome e stesso Paese nel registro mondiale LEI"};
}
const french="https://recherche-entreprises.api.gouv.fr/search?q=";
// SARL (54xx) and SAS (57xx) cannot offer their shares to the public: they are private by law.
export const privateForm=code=>/^(?:54|57)\d\d$/.test(String(code??""));
async function byFrenchRegister(input,fetcher){
 const wanted=core(input.name),rows=JSON.parse(await read(french+encodeURIComponent(input.name)+"&page=1&per_page=25",fetcher)).results??[];
 const found=rows.filter(r=>/^\d{9}$/.test(r?.siren)&&core(r.nom_raison_sociale)===wanted);
 if(found.length!==1||!privateForm(found[0].nature_juridique))return null;
 const siren=found[0].siren;
 // A company with an LEI is identifiable: it must not be answered as "private".
 const lei=JSON.parse(await read(gleif+"?filter%5Bentity.registeredAs%5D="+siren,fetcher));
 if(!Array.isArray(lei.data)||lei.data.length)return null;
 const url=french+siren,page=await read(url,fetcher),name=JSON.stringify(found[0].nom_raison_sociale).slice(1,-1);
 const quote=[`"nom_raison_sociale":"${name}"`,`"nom_raison_sociale": "${name}"`].find(q=>page.includes(q));
 if(!quote||!page.includes(siren))return null;
 return {outcome:"NOT_A_COMPANY",answer:{kind:"private"},evidence:{url,quote},source:"Registro francese delle imprese",proof:"SIREN "+siren+", forma giuridica "+found[0].nature_juridique+" (non quotabile), nessun codice LEI"};
}
const chile="https://www.cmfchile.cl/institucional/mercados/";
const plain=s=>s.replace(/<[^>]*>/g," ").replace(/&nbsp;/gi," ").replace(/&amp;/gi,"&").replace(/&([aeioun])(?:acute|tilde|uml);/gi,"$1").replace(/&#(\d+);/g,(_,n)=>Number(n)<0x110000?String.fromCodePoint(n):" ").replace(/\s+/g," ").trim();
export function chileanFund(name,html){
 const wanted=norm(name),found=new Map();
 for(const m of html.matchAll(/<a\b[^>]*href=["']([^"']*entidad\.php\?[^"']*rut=(\d+)[^"']*)["'][^>]*>([\s\S]{1,400}?)<\/a>/gi)){
  const text=plain(m[3]);
  if(norm(text)===wanted)found.set(m[2],{rut:m[2],text,url:new URL(m[1].replaceAll("&amp;","&"),chile).href});
 }
 const [one]=found.values();
 return found.size===1&&one.url.startsWith(chile)?one:null;
}
async function byChileanRegister(input,fetcher){
 for(const state of ["VI","NV"]){
  const fund=chileanFund(input.name,await read(chile+"consulta.php?mercado=V&Estado="+state+"&entidad=FINRE",fetcher));
  if(!fund)continue;
  const page=plain(await read(fund.url,fetcher));
  if(!page.includes(fund.text)||!/tipo de fondo de inversi/i.test(page))return null;
  return {outcome:"NOT_A_COMPANY",answer:{kind:"fund"},evidence:{url:fund.url,quote:fund.text},source:"CMF Cile",proof:"RUT "+fund.rut+", iscritto dall'autorità come fondo di investimento"};
 }
 return null;
}
// Returns a proven answer, or null. A source that does not respond throws, so the item is tried again.
export async function solveCompany(input,fetcher=fetch){
 if(typeof input?.name!=="string"||!input.name.trim()||input.name.length>200||input.market!=null&&!/^[A-Z]{2}$/.test(input.market))return null;
 if(input.market==="CL"&&/\bFONDO DE INVERSION\b/.test(norm(input.name)))return byChileanRegister(input,fetcher);
 const lei=await byLei(input,fetcher);
 if(lei)return lei;
 return input.market==="FR"?byFrenchRegister(input,fetcher):null;
}
