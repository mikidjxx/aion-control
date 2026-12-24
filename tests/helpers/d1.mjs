import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync,readdirSync} from "node:fs";
// The live schema in memory, with D1's interface. 0004 (AIONC transfers) is not applied live either.
export function database(){
 const sql=new DatabaseSync(":memory:"),read=f=>sql.exec(readFileSync(new URL(f,import.meta.url),"utf8"));
 read("../../schema.sql");
 for(const f of readdirSync(new URL("../../migrations/",import.meta.url)).sort())if(!/^000[14]/.test(f))try{read("../../migrations/"+f)}catch{}
 const statement=q=>{
  const st=sql.prepare(q);let args=[];
  // node:sqlite does not count rows like D1: one row read per result is enough here.
  const s={bind(...x){assert.ok(x.length<=100,"D1 allows 100 parameters");args=x;return s},
   async run(){const r=st.run(...args);return {results:[],meta:{changes:Number(r.changes),rows_read:0,rows_written:Number(r.changes)}}},
   async all(){const results=st.all(...args);return {results,meta:{rows_read:results.length,rows_written:0}}},async first(){return st.get(...args)??null},returns:st.columns().length>0};
  return s;
 };
 return {sql,prepare:statement,async batch(list){const out=[];for(const s of list)out.push(await(s.returns?s.all():s.run()));return out}};
}
