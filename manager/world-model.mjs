export function worldSnapshot(records,now=Date.now()){
 return records.filter(r=>typeof r.source==="string"&&r.source.startsWith("https://")&&Number.isFinite(r.observedAt)&&r.observedAt<=now&&Number.isFinite(r.ttlMs)&&r.ttlMs>0).map(r=>({claim:r.claim,source:r.source,observedAt:r.observedAt,stale:now-r.observedAt>r.ttlMs,verification:"unverified"}));
}
