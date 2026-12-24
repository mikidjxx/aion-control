// Lets AION receive a key without the key ever being written in chat, code or logs.
// The Worker makes a key pair and publishes only the public half in D1. Whoever holds the secret encrypts it with
// that half and writes back the result. The private half is itself locked with a secret that only the Worker has.
export const VAULT_SCHEMA=`CREATE TABLE IF NOT EXISTS worker_vault(
 name TEXT PRIMARY KEY,public_key TEXT NOT NULL,private_key TEXT NOT NULL,secret TEXT,created_at INTEGER NOT NULL) WITHOUT ROWID`;
const RSA={name:"RSA-OAEP",hash:"SHA-256"};
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))),bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
async function lock(env,name){
 const base=await crypto.subtle.importKey("raw",new TextEncoder().encode(env.AION_VIEW_TOKEN),"HKDF",false,["deriveKey"]);
 return crypto.subtle.deriveKey({name:"HKDF",hash:"SHA-256",salt:new Uint8Array(32),info:new TextEncoder().encode("aion-vault:"+name)},base,{name:"AES-GCM",length:256},false,["encrypt","decrypt"]);
}
// The secret, or null while it has not been handed over yet.
export async function openVault(env,name,now=Date.now()){
 if(!env.DB||!env.AION_VIEW_TOKEN)return null;
 let row;
 try{row=await env.DB.prepare("SELECT private_key,secret FROM worker_vault WHERE name=?").bind(name).first()}
 catch{await env.DB.prepare(VAULT_SCHEMA).run()}
 if(!row){
  const pair=await crypto.subtle.generateKey({...RSA,modulusLength:2048,publicExponent:new Uint8Array([1,0,1])},true,["encrypt","decrypt"]);
  const iv=crypto.getRandomValues(new Uint8Array(12)),raw=await crypto.subtle.exportKey("pkcs8",pair.privateKey);
  const sealed=await crypto.subtle.encrypt({name:"AES-GCM",iv},await lock(env,name),raw);
  await env.DB.prepare("INSERT OR IGNORE INTO worker_vault(name,public_key,private_key,created_at) VALUES(?,?,?,?)")
   .bind(name,b64(await crypto.subtle.exportKey("spki",pair.publicKey)),b64(iv)+"."+b64(sealed),now).run();
  return null;
 }
 if(!row.secret)return null;
 try{
  const [iv,sealed]=row.private_key.split(".").map(bytes);
  const raw=await crypto.subtle.decrypt({name:"AES-GCM",iv},await lock(env,name),sealed);
  const key=await crypto.subtle.importKey("pkcs8",raw,RSA,false,["decrypt"]);
  return new TextDecoder().decode(await crypto.subtle.decrypt(RSA,key,bytes(row.secret)));
 }catch{console.warn("vault_locked");return null}
}
export async function seal(publicKey,secret){
 const key=await crypto.subtle.importKey("spki",bytes(publicKey),RSA,false,["encrypt"]);
 return b64(await crypto.subtle.encrypt(RSA,key,new TextEncoder().encode(secret)));
}
