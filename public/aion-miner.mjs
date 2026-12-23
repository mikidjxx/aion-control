// Local, foreground only. No sockets, keys, ledger writes or scheduled jobs.
import {createHash} from 'node:crypto';
import {readFileSync,statSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const sha=s=>createHash('sha256').update(s).digest('hex');
const limit=1_000_000;
export function challenge(snapshot){
 const {symbol,supplyMinor,events}=snapshot;
 if(symbol!=='AIONC'||snapshot.internalOnly!==true||!Number.isSafeInteger(supplyMinor)||supplyMinor<=0||
 !Array.isArray(events)||!events.length||events.length>50)throw Error('Registro non valido');
 const ids=new Set();
 const rows=events.map(({id,units,reason,created_at})=>{
  if(![id,reason,created_at].every(x=>typeof x==='string'&&x.length>0&&x.length<=256)||
  !Number.isSafeInteger(units)||units<=0||ids.has(id))throw Error('Evento non valido');
  ids.add(id);
  return [id,units,reason,created_at];
 }).sort(([a],[b])=>a<b?-1:a>b?1:0);
 return sha(JSON.stringify(['AIONC-lab-v1',supplyMinor,rows]));
}
export function mine(snapshot,max=limit){
 if(!Number.isSafeInteger(max)||max<1||max>limit)throw Error('Limite non valido');
 const job=challenge(snapshot),start=performance.now();
 for(let nonce=0;nonce<max;nonce++){
  if(nonce%1024===0&&performance.now()-start>5000)break;
  const hash=sha(job+':'+nonce);
  if(hash.startsWith('0000'))return {mode:'local-lab',job,nonce,hash,attempts:nonce+1,credited:false};
 }
 throw Error('Limite raggiunto, nessuna prova');
}
export function verify(snapshot,p){
 return p?.mode==='local-lab'&&p.credited===false&&p.job===challenge(snapshot)&&
 Number.isSafeInteger(p.nonce)&&p.nonce>=0&&p.nonce<limit&&p.attempts===p.nonce+1&&
 p.hash===sha(p.job+':'+p.nonce)&&p.hash.startsWith('0000');
}
// BIP173, lowercase mainnet P2WPKH only.
export function pool(address){
 if(!/^bc1q[02-9ac-hj-np-z]{38}$/.test(address))throw Error('Indirizzo BTC non supportato');
 const digits=[...address.slice(3)].map(ch=>'qpzry9x8gf2tvdw0s3jn54khce6mua7l'.indexOf(ch));
 let chk=1;
 for(const n of [3,3,0,2,3,...digits]){
  const top=chk>>>25;
  chk=((chk&0x1ffffff)<<5)^n;
  [0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3].forEach((g,i)=>{if(top&(1<<i))chk^=g});
 }
 if(chk!==1)throw Error('Checksum BTC non valido');
 return {host:'stratum.ckpool.org',port:3333,username:address,password:'x',connected:false};
}
function load(path){
 if(!path||!statSync(path).isFile()||statSync(path).size>262144)throw Error('File non valido');
 return JSON.parse(readFileSync(path,'utf8'));
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const [op,file,proof]=process.argv.slice(2);
 try{
  if(op==='mine')console.log(JSON.stringify(mine(load(file))));
  else if(op==='verify'){
   if(!verify(load(file),load(proof)))throw Error('Prova non valida');
   console.log('Prova valida per questa istantanea. Nessun accredito.');
  }else if(op==='pool')console.log(JSON.stringify(pool(process.env.AION_BTC_ADDRESS)));
  else throw Error('Uso: mine registro.json | verify registro.json prova.json | pool con AION_BTC_ADDRESS');
 }catch(e){console.error(e instanceof SyntaxError?'JSON non valido':e.message);process.exitCode=1}
}
