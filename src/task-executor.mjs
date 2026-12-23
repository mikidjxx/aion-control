import {planTask} from "./task-planner.mjs";
export function executeTask(task,policy){
 const plan=planTask(task,policy);
 if(plan.status!=="planned")return plan;
 let output;
 try{
 if(task.kind==="json_validation"){JSON.parse(task.input);output={valid:true};}
 else if(task.kind==="text_summary"){output={extract:task.input.split(/(?<=[.!?])\s+/).slice(0,3).join(" "),method:"first_three_sentences"};}
 else if(task.kind==="public_data_extraction"){const obj=JSON.parse(task.input);if(!Array.isArray(task.fields)||task.fields.length>20)throw Error("invalid fields");output=Object.fromEntries(task.fields.filter(k=>typeof k==="string"&&Object.hasOwn(obj,k)).map(k=>[k,obj[k]]));}
 else if(task.kind==="text_statistics"){output={characters:Array.from(task.input).length,words:task.input.trim()?task.input.trim().split(/\s+/u).length:0,lines:task.input?task.input.split(/\r?\n/u).length:0};}
 else if(task.kind==="json_canonicalization"){const canonical=v=>Array.isArray(v)?v.map(canonical):v!==null&&typeof v==="object"?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k])])):v;output={json:JSON.stringify(canonical(JSON.parse(task.input)))};}
 else if(task.kind==="line_deduplication"){const lines=task.input.split(/\r?\n/u);const unique=[...new Set(lines)];output={text:unique.join("\n"),removed:lines.length-unique.length};}
 if(!output||JSON.stringify(output).length>60000)throw Error("invalid output");
 return {status:"review_required",taskId:task.id,output,submitted:false,paid:false};
 }catch(e){return {status:"failed",taskId:task.id,error:String(e.message).slice(0,150)}}
}
