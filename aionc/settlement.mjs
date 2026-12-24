// Turns an export of aionc_ledger into the registry total and fingerprint that the AIONC constructor takes. Reads only, signs nothing.
// Usage: node aionc/settlement.mjs ledger.json   (an array of rows, or the wrangler d1 --json output)
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";

export function settlement(rows){
 if(!Array.isArray(rows)||!rows.length)throw new Error("empty registry");
 const seen=new Set();
 let total=0n;
 const lines=rows.map(({id,account,units,reason})=>{
  if(typeof id!=="string"||!id||seen.has(id))throw new Error("missing or repeated id: "+id);
  if(!Number.isSafeInteger(units)||units<=0)throw new Error("invalid units: "+id);
  seen.add(id);
  total+=BigInt(units);
  return JSON.stringify([id,account,units,reason]);
 }).sort();
 return {registryUnits:total.toString(),registryHash:"0x"+createHash("sha256").update(lines.join("\n")).digest("hex"),entries:rows.length};
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const data=JSON.parse(readFileSync(process.argv[2],"utf8"));
 console.log(JSON.stringify(settlement(data[0]?.results??data),null,1));
}
