import {sources,research} from "../src/knowledge.mjs";
const names=Object.keys(sources);
const results=[];
for(let i=0;i<names.length;i+=8){
 const batch=await research("open source software",names.slice(i,i+8));
 for(const r of batch)results.push({source:r.name,ok:r.data!==undefined,status:r.status??null,error:r.error??null});
}
console.log(JSON.stringify({checkedAt:new Date().toISOString(),results},null,2));
