// HTTP retry instructions belong to the responding provider, never the whole router.
export function retryAfterMs(response,now=Date.now()){
 const raw=response.headers?.get("retry-after")?.trim();
 if(!raw)return 0;
 if(/^\d+$/.test(raw)){
  const ms=Number(raw)*1000;
  return Number.isSafeInteger(ms)&&ms<=8640000000000000-now?ms:0;
 }
 if(!/[a-z]/i.test(raw))return 0;
 const at=Date.parse(raw);
 return Number.isFinite(at)?Math.max(0,at-now):0;
}
export function providerHttpError(response,prefix="Provider unavailable: "){
 const error=Error(prefix+response.status);
 if(response.status===429||response.status>=500)error.retryAfterMs=retryAfterMs(response);
 return error;
}
