import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {zeroGPUAdmission} from "../src/zerogpu-controller.mjs";
const now=Date.UTC(2026,11,29);
test("controller reserves each submission and denies exhausted quota",async()=>{
 const sql=new DatabaseSync(":memory:");
 const db={prepare(q){const stmt=sql.prepare(q);let args=[];return {bind(...a){args=a;return this},run(){return {meta:stmt.run(...args)}}}}};
 let calls=0;
 const fetcher=async()=>{calls++;return Response.json({current:100,base:100,resetsAt:now+3600000,runs:{remaining:8,limit:8,resetsAt:now+7200000}})};
 const admit=zeroGPUAdmission({db,token:"test",seconds:40,fetcher,clock:()=>now});
 assert.equal(await admit(),true);
 assert.equal(await admit(),true);
 assert.equal(await admit(),false);
 assert.equal(calls,3);
 sql.close();
});
test("controller fails closed on missing credentials or quota endpoint failure",async()=>{
 const fetcher=async()=>new Response("",{status:503});
 assert.equal(await zeroGPUAdmission({db:{},token:"test",seconds:30,fetcher,clock:()=>now})(),false);
 assert.equal(await zeroGPUAdmission({db:{},seconds:30,fetcher,clock:()=>now})(),false);
});
