import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {DatabaseSync} from "node:sqlite";
import {checkMarkup,checkSite,siteChecks,siteUrl} from "../src/site-check.mjs";
import {onRequestGet,onRequestPost} from "../functions/api/sites.js";
const sample=fs.readFileSync(new URL("./site-check-sample.html",import.meta.url),"utf8");
const counts=html=>Object.fromEntries(checkMarkup(html).findings.map(f=>[f.id,f.count]));
function d1(){const db=new DatabaseSync(":memory:");return {prepare(sql){let v=[];return {bind(...x){v=x;return this},async run(){return db.prepare(sql).run(...v)},async all(){return {results:db.prepare(sql).all(...v)}}}}}}
const serve=html=>async()=>new Response(html,{headers:{"Content-Type":"text/html"}});
test("the sample shop shows every known error, with the same counts as the browser check",()=>{
 assert.deepEqual(counts(sample),{lang:1,title:1,zoom:1,image:3,link:1,button:1,field:2,click:3});
});
test("a correct page has no findings",()=>{
 const html='<!doctype html><html lang="it"><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Negozio</title></head><body>'+
  '<!-- <img src=x> --><script>"<img src=y>"</script><img src=a alt=""><img src=b alt="Vaso"><a href="/"><img src=c alt="Home"></a><a href="/x" aria-label="Carrello"><svg></svg></a>'+
  '<button><svg><title>Cerca</title></svg></button><label for="m">Email</label><input id="m"><label>Paese <select><option>IT</option></select></label><input type="hidden"><input type="submit"><img hidden src=z><iframe title="Mappa"></iframe></body></html>';
 assert.deepEqual(counts(html),{});
});
test("an svg title does not name the page, and a script-only page is not called clean",()=>{
 const r=checkMarkup('<html lang="it"><head></head><body><svg><title>Logo</title></svg><div id="root"></div></body></html>');
 assert.deepEqual(r.findings.map(f=>f.id),["title"]);assert.equal(r.readable,false);
});
test("a clickable element needs a reachable tabindex",()=>{
 const page=t=>'<html lang="it"><head><title>x</title></head><body><div onclick="save()" '+t+">Salva</div></body></html>";
 assert.deepEqual(counts(page('tabindex="-1"')),{click:1});assert.deepEqual(counts(page('tabindex="0"')),{});
});
test("only public https pages are read",()=>{
 assert.equal(siteUrl("esempio.it/negozio?x=1"),"https://esempio.it/negozio");
 for(const u of ["http://esempio.it","https://127.0.0.1/","https://u:p@esempio.it","https://esempio.it:8443","https://a.internal","ftp://x.it",""])assert.equal(siteUrl(u),null,u);
});
test("a second check keeps the earlier count, and failures save nothing",async()=>{
 const db=d1();assert.deepEqual(await siteChecks(db),[]);
 assert.deepEqual(await checkSite(db,"esempio.it",{fetcher:async()=>new Response("",{status:403})}),{error:"refused"});
 assert.deepEqual(await checkSite(db,"esempio.it",{fetcher:async()=>new Response(null,{status:302,headers:{location:"http://10.0.0.1/"}})}),{error:"redirect"});
 assert.deepEqual(await siteChecks(db),[]);
 await checkSite(db,"esempio.it",{fetcher:serve(sample),now:1});
 await checkSite(db,"esempio.it",{fetcher:serve(sample.replaceAll("<img ",'<img alt="Foto" ')),now:2});
 const [row,...rest]=await siteChecks(db);
 assert.equal(rest.length,0);assert.equal(row.previous,13);assert.equal(row.total,10);
});
test("the route needs the dashboard token",async()=>{
 const env={AION_VIEW_TOKEN:"t",DB:d1()},ask=(method,token,body)=>new Request("https://x/api/sites",{method,headers:{Authorization:"Bearer "+token},body});
 assert.equal((await onRequestGet({env,request:ask("GET","no")})).status,401);
 assert.equal((await onRequestPost({env,request:ask("POST","no","{}")})).status,401);
 assert.equal((await onRequestPost({env,request:ask("POST","t",'{"url":"http://localhost"}')})).status,400);
 assert.deepEqual((await (await onRequestGet({env,request:ask("GET","t")})).json()).checks,[]);
});
