// Public issue triage. Closed and elapsed items cannot enter the work queue.
// A date without a timezone gets a conservative grace day to avoid early exclusion.
export function deadline(body){
 const line=String(body??"").slice(0,12000).split("\n").find(x=>/^\s*(?:[-*# ]+)?(?:deadline|scadenza|closes)\s*[:*]/i.test(x));
 if(!line)return null;
 const epoch=line.match(/\bunix\s*[:=]?\s*[`"']?(\d{10})\b/i);
 if(epoch)return {until:Number(epoch[1])*1000,method:"unix"};
 const iso=line.match(/\b(20\d\d-\d\d-\d\d)(?:T\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:\d\d))?/);
 if(!iso)return null;
 const t=Date.parse(iso[0]);
 if(!Number.isFinite(t)||!Number.isFinite(Date.parse(iso[1]))||new Date(Date.parse(iso[1])).toISOString().slice(0,10)!==iso[1])return null;
 return iso[0]===iso[1]?{until:t+172800000,method:"date_with_grace"}:{until:t,method:"iso"};
}
export function auditIssue(item,now=Date.now()){
 const evidence=deadline(item?.body);
 const reason=item?.state==="closed"?"closed":evidence&&evidence.until<=now?"expired":item?.state!=="open"?"unknown":"review_required";
 return {url:item?.html_url??null,state:item?.state??null,reason,deadline:evidence?new Date(evidence.until).toISOString():null,method:evidence?.method??null,credited:false};
}
export function auditBatch(items,now=Date.now()){
 const unique=new Map();
 for(const x of items){
  if(!/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/issues\/\d+$/.test(x?.html_url??""))continue;
  const row=auditIssue(x,now),prior=unique.get(row.url);
  if(!prior||row.reason==="closed"||(prior.reason!=="closed"&&row.reason==="expired"))unique.set(row.url,row);
 }
 return [...unique.values()];
}
