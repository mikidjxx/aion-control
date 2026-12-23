import test from "node:test";
import assert from "node:assert/strict";
import {scanGroups} from "../src/parallel-scan.mjs";
import {research} from "../src/knowledge.mjs";
import {reviewEvidence} from "../src/execution-intelligence.mjs";
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
test("cap at three independent sources, maintain order and isolate failures",async()=>{
 const names=["hackernews","githubissues","europepmc","crates","crossref"];
 const metrics={};let count=0;
 const r=await research("test",[...names,names[0]],{width:500,metrics,fetcher:async url=>{
  count++;await delay(url.includes("algolia")?25:2);
  if(url.includes("github.com"))throw Error("offline");
  return Response.json({ok:true});
 }});
 assert.deepEqual(r.map(x=>x.name),names);assert.equal(count,5);assert.equal(metrics.peak,3);
 assert.equal(metrics.calls,5);assert.equal(metrics.successful,4);assert.equal(r[1].error,"offline");
});
test("shared provider gets no overlap, only its own calls are spaced",async()=>{
 const events=[];
 await scanGroups(["a","b","a2"],s=>s[0],async s=>{events.push(s);return {data:1}},{sleep:async ms=>events.push(ms)});
 assert.deepEqual(events,["a","b",1100,"a2"]);
});
test("serial rollback, shared cooldown and no additional requests",async()=>{
 const metrics={};const out=await research("test",["github","hackernews","crossref"],{metrics,width:1,cooldowns:{"github-search":Date.now()+60000},fetcher:async()=>Response.json({})});
 assert.equal(metrics.peak,1);assert.equal(metrics.calls,2);assert.equal(metrics.skipped,1);assert.equal(out[0].skipped,true);
});
test("screen conflicts and duplicates before truncating to four, never authorize",()=>{
 const items=Array.from({length:6},(_,id)=>({title:"Task",id,body:"Bounty",url:"https://example.com/"+id}));
 items.push({...items[0],body:"100 USDC, AI agents not allowed"},{...items[1],id:7,body:"2 USDC. Automation allowed."},{...items[2],id:8,state:"closed"});
 const r=reviewEvidence([{name:"githubissues",data:{items}}]);
 assert.equal(r.reviewed,7);assert.equal(r.conflicts,1);assert.equal(r.candidates.length,4);assert.equal(r.candidates[0].id,"7");
 assert.ok(r.candidates.every(x=>!x.eligible&&x.id!=="0"));assert.equal(r.credited,false);
});
