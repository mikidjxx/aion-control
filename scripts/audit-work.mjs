import {readFileSync} from "node:fs";
import {auditBatch} from "../src/work-audit.mjs";
import {reconcileIdentity} from "../src/identity-review.mjs";
const input=JSON.parse(readFileSync(0,"utf8"));
if(input.issues){
 const rows=auditBatch(input.issues);
 console.log(JSON.stringify({checkedAt:new Date().toISOString(),rows},null,2));
}else if(input.item&&input.document&&input.record){
 console.log(JSON.stringify(reconcileIdentity(input.item,input.document,input.record),null,2));
}else throw Error("Expected issues or item, document and record");
