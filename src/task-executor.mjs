import {planTask} from "./task-planner.mjs";
export function executeTask(task,policy){
 const plan=planTask(task,policy);
 if(plan.status!=="planned")return plan;
 let output;
 try{
 if(task.kind==="json_validation"){JSON.parse(task.input);output={valid:true};}
 else if(task.kind==="text_summary"){output={extract:task.input.split(/(?<=[.!?])\s+/).slice(0,3).join(" "),method:"first_three_sentences"};}
 else if(task.kind==="public_data_extraction"){const obj=JSON.parse(task.input);if(!Array.isArray(task.fields)||task.fields.length>20)throw Error("invalid fields");output=Object.fromEntries(task.fields.filter(k=>typeof k==="string"&&Object.hasOwn(obj,k)).map(k=>[k,obj[k]]));}
 return {status:"review_required",taskId:task.id,output,submitted:false,paid:false};
 }catch(e){return {status:"failed",taskId:task.id,error:String(e.message).slice(0,150)}}
}
