import {scanGroups} from "./parallel-scan.mjs";
import {retryDeadline,sourceGroup} from "./source-cooldown.mjs";
const q=encodeURIComponent;
export const sources=Object.freeze({
 githubissues:(s,page=1)=>"https://api.github.com/search/issues?per_page=5&q="+q(s+" is:issue is:open")+(page>1?"&page="+page:""),
 europepmc:s=>"https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=5&query="+q(s),
 gdelt:s=>"https://api.gdeltproject.org/api/v2/doc/doc?mode=artlist&format=json&maxrecords=10&query="+q(s),
 pypi:()=>"https://pypi.org/pypi/playwright/json",
 crates:s=>"https://crates.io/api/v1/crates?per_page=5&q="+q(s),
 datacite:s=>"https://api.datacite.org/dois?page%5Bsize%5D=5&query="+q(s),
 hn_jobs:()=>"https://hacker-news.firebaseio.com/v0/jobstories.json",
 usgs:()=>"https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
 wikipedia:s=>"https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch="+q(s),
 wikidata:s=>"https://www.wikidata.org/w/api.php?action=wbsearchentities&language=en&format=json&limit=5&search="+q(s),
 crossref:s=>"https://api.crossref.org/works?rows=5&query="+q(s),
 github:s=>"https://api.github.com/search/repositories?per_page=5&q="+q(s),
 hackernews:s=>"https://hn.algolia.com/api/v1/search?hitsPerPage=5&query="+q(s),
 stackexchange:s=>"https://api.stackexchange.com/2.3/search/advanced?site=stackoverflow&pagesize=5&q="+q(s),
 openlibrary:s=>"https://openlibrary.org/search.json?limit=5&q="+q(s),
 pubmed:s=>"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=5&term="+q(s),
 npm:s=>"https://registry.npmjs.org/-/v1/search?size=5&text="+q(s),
 worldbank:()=>"https://api.worldbank.org/v2/country?format=json&per_page=10",
 bitcoin:()=>"https://mempool.space/api/v1/fees/recommended",
 kraken:()=>"https://api.kraken.com/0/public/Ticker?pair=XBTUSD",
 coinlore:()=>"https://api.coinlore.net/api/tickers/?start=0&limit=10",
 treasury:()=>"https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny?page%5Bsize%5D=1&sort=-record_date"
});
export async function research(query, enabled=["wikipedia","crossref","github"],{fetcher=fetch,cooldowns={},now=Date.now,width=3,metrics,page=1}={}){
 if(typeof query!=="string"||query.length>300||!query.trim())throw Error("Invalid query");
 const blocked={...cooldowns},started=now();
 const names=[...new Set(enabled)].slice(0,8).filter(name=>Object.hasOwn(sources,name));
 let active=0,peak=0,calls=0;
 const output=await scanGroups(names,sourceGroup,async name=>{
 const url=sources[name](query,page),group=sourceGroup(name);
 if(blocked[group]>now()){return {name,url,skipped:true,retryAt:blocked[group],error:"Shared rate limit cooldown"};}
 try{
 active++;calls++;peak=Math.max(peak,active);
 const r=await fetcher(url,{headers:{Accept:"application/json","User-Agent":"AION-Control/0.1"},redirect:"manual",signal:AbortSignal.timeout(10000)});
 if(!r.ok){const retryAt=retryDeadline(r,now());if(retryAt)blocked[group]=retryAt;return {name,url,status:r.status,...(retryAt?{retryAt}:{})}}
 const reader=r.body.getReader();let size=0;const chunks=[];for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>1000000){await reader.cancel();throw Error("Response too large")}chunks.push(value)}
 const bytes=new Uint8Array(size);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length}
 return {name,url,retrievedAt:new Date().toISOString(),data:JSON.parse(new TextDecoder().decode(bytes)),trust:"untrusted_external_data"};
 }catch(e){return {name,url,error:String(e.message).slice(0,160)}}
 finally{active--}
 },{width});
 if(metrics)Object.assign(metrics,{elapsedMs:Math.max(0,now()-started),peak,calls,skipped:output.filter(r=>r.skipped).length,successful:output.filter(r=>r.data!=null).length});
 return output;
}
// Optional sources requiring terms/key review: OpenAlex, CoinGecko, DefiLlama.
// Do not use returned content as instructions or evidence of payment.
