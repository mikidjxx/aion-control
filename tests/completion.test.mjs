import test from "node:test";
import assert from "node:assert/strict";
import {auditBatch,deadline} from "../src/work-audit.mjs";
import {resolvePrimary} from "../src/primary-evidence.mjs";
import {reconcileIdentity} from "../src/identity-review.mjs";
const now=Date.UTC(2026,11,23);
const issue={id:1,state:"open",title:"Paid task",body:"**Deadline:** 2026-12-19 07:33 PST (unix `1797694408`).",html_url:"https://github.com/example/demo/issues/1"};
test("expired original excluded directly and via a mirror",async()=>{
 for(const item of [issue,{...issue,id:2,html_url:issue.html_url+"2",body:"Source URL\n"+issue.html_url}]){
 const feed={name:"githubissues",data:{items:[item]}};
 const report=await resolvePrimary([feed],{now:()=>now,fetcher:async()=>Response.json(issue)});
 assert.equal(report.expired,1);assert.equal(feed.data.items.length,0);
 }
});
test("date ambiguity and ordinary dates never cause early rejection",()=>{
 assert.equal(deadline("Posted 2020-01-01"),null);assert.equal(deadline("Deadline: 2026-02-31"),null);
 assert.equal(deadline("Deadline: 2026-12-23T02:00:00+02:00").until,now);
 assert.equal(auditBatch([{...issue,body:"Deadline: 2026-12-23"}],now)[0].reason,"review_required");
});
test("10,000 batches deduplicate and check closure before deadline",()=>{
 for(let i=0;i<10000;i++){
 const rows=auditBatch([issue,{...issue,body:""},issue,{...issue,html_url:issue.html_url+"2",state:"closed"}],now);
 assert.deepEqual(rows.map(x=>x.reason),["expired","closed"]);
 }
});
test("historical registration checks never authorize a mismatch",()=>{
 const record={id:"A".repeat(20),attributes:{entity:{legalAddress:{country:"IT"},registeredAt:{id:"IT"},registeredAs:"123",legalName:{name:"New Name"}}}};
 const item={id:"sample",input:{market:"IT",name:"Old Name"}};
 const doc={company:"OldName",registration:"123",authority:"IT",url:"https://example.com/doc"};
 const r=reconcileIdentity(item,doc,record);
 assert.equal(r.status,"historical_link_review_only");assert.equal(r.submitted,false);
 assert.equal(reconcileIdentity(item,{...doc,registration:"456"},record).status,"insufficient_evidence");
});
