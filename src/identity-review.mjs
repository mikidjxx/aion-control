// Historical evidence is an input for review, never a submission permission.
const compact=s=>String(s??"").normalize("NFKC").toUpperCase().replace(/[^\p{L}\p{N}]/gu,"");
export function reconcileIdentity(item,document,record){
 const entity=record?.attributes?.entity,history=compact(document?.company),input=compact(item?.input?.name);
 const trace=["compare_current_name"];
 const result={item:item?.id,submitted:false,credited:false,trace};
 if(!entity||!input||!record.id||!/^[A-Z0-9]{20}$/.test(record.id)||entity.category==="FUND"||entity.legalAddress?.country!==item.input.market)return {...result,status:"insufficient_evidence"};
 if(compact(entity.legalName?.name)===input)return {...result,status:"current_name_candidate",lei:record.id};
 trace.push("check_historical_registration");
 if(!history||history!==input||!document.registration||document.registration!==entity.registeredAs||
 document.authority!==entity.registeredAt?.id||!document.authority||!/^https:\/\//.test(document.url??""))return {...result,status:"insufficient_evidence"};
 return {...result,status:"historical_link_review_only",currentName:entity.legalName.name,lei:record.id,registry:"https://api.gleif.org/api/v1/lei-records/"+record.id,historicalSource:document.url};
}
