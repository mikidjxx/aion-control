// Evaluate technology records supplied by authorized research adapters.
// No automatic downloads, installation, execution or deployment.
export function scout(records){
 const seen=new Set();
 return records.filter(r=>{
 if(!r||typeof r.id!=="string"||seen.has(r.id)||typeof r.name!=="string"||typeof r.source!=="string")return false;
 try{const u=new URL(r.source);if(u.protocol!=="https:"||u.username||u.password)return false;}catch{return false;}
 if(r.licenseReviewed!==true||r.zeroCostVerified!==true||r.integrationAllowed!==true)return false;
 seen.add(r.id);return true;
 }).map(r=>({id:r.id,name:r.name,source:r.source,capabilities:Array.isArray(r.capabilities)?r.capabilities.filter(x=>typeof x==="string"):[],state:"pending_review",installationAuthorized:false}));
}
