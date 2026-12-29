import {audioProbe,audioProbeAvailable} from "./studio-audio-preflight.mjs";
import {freeSvaraUsage} from "./svara-tts.mjs";
// Account preflights are read-only. A balance never authorizes inference or purchases.
const validKey=k=>typeof k==="string"&&k.trim()===k&&k.length>0&&k.length<=2048&&!/[\s\x00-\x1f\x7f]/.test(k);
const binding={tripo:"TRIPO_API_KEY",sogni:"SOGNI_API_KEY",vercel:"AI_GATEWAY_API_KEY",svara:"SVARA_API_KEY",kie:"KIE_API_KEY",wavespeed:"WAVESPEED_API_KEY",piapi:"PIAPI_API_KEY",novita:"NOVITA_API_KEY",replicate:"REPLICATE_API_TOKEN"};
export const accountProbeAvailable=(env,name)=>audioProbeAvailable(env,name)||(name!=="svara"||env.AION_SVARA_ACCOUNT_PREFLIGHT==="true"&&env.AION_SVARA_ZERO_SPEND!=="confirmed")&&Object.hasOwn(binding,name)&&validKey(env[binding[name]])&&env.AION_PAUSED!=="true"&&env.AION_DIAGNOSTICS_ENABLED!=="false";
const decimal=v=>typeof v==="string"&&/^-?\d{1,40}(?:\.\d{1,40})?$/.test(v);
const positive=v=>decimal(v)&&!v.startsWith("-")&&/[1-9]/.test(v);
const zero=v=>decimal(v)&&!/[1-9]/.test(v);
async function get(fetcher,url,key,apiKey=false){
 const r=await fetcher(url,{method:"GET",redirect:"error",signal:AbortSignal.timeout(12000),headers:{...(apiKey?{"x-api-key":key}:{Authorization:"Bearer "+key}),Accept:"application/json","Content-Type":"application/json"}});
 if(r.status!==200){await r.body?.cancel();throw Error("account_http_"+r.status)}
 if(!r.body||!/application\/json/i.test(r.headers.get("content-type")??"")){await r.body?.cancel();throw Error("account_invalid_response")}
 const reader=r.body.getReader(),decoder=new TextDecoder();let raw="",bytes=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;bytes+=value.length;if(bytes>64000)throw Error("account_invalid_response");raw+=decoder.decode(value,{stream:true})}raw+=decoder.decode()}
 finally{await reader.cancel().catch(()=>{})}
 try{return JSON.parse(raw)}catch{throw Error("account_invalid_response")}
}
export const accountProbeError=e=>/^account_(http_[0-9]{3}|invalid_response|not_configured)$/.test(e?.message??"")?e.message:"account_probe_failed";
export async function accountProbe(env,name,fetcher=fetch){
 if(!accountProbeAvailable(env,name))throw Error("account_not_configured");
 if(audioProbeAvailable(env,name))return audioProbe(env,name,fetcher);
 const key=env[binding[name]];
 // No raw balance, account ID, subscription record or API response is returned or stored.
 if(name==="tripo"){
  const d=await get(fetcher,"https://openapi.tripo3d.ai/v3/account/balance",key),b=d?.data;
  if(d?.code!==0||b?.currency!=="USD"||!Number.isFinite(b.balance)||b.balance<0||!Number.isFinite(b.frozen)||b.frozen<0||!decimal(b.balance_amount)||!decimal(b.frozen_amount)||b.balance_amount.startsWith("-")||b.frozen_amount.startsWith("-")||Math.abs(Number(b.balance_amount)-b.balance/100)>0.005||Math.abs(Number(b.frozen_amount)-b.frozen/100)>0.005)throw Error("account_invalid_response");
  // API wallet is separate from Studio. Neither a positive nor frozen balance proves free credits.
  if(b.frozen>0)return "tripo_frozen_credit_origin_unverified";
  return b.balance>0?"tripo_api_credit_origin_unverified":"tripo_api_no_credit";
 }
 if(name==="sogni"){
  const b=await get(fetcher,"https://api.sogni.ai/v4/account/balance",key),spark=b?.data?.spark,sogni=b?.data?.sogni;
  if(b?.status!=="success"||!decimal(spark?.net)||!decimal(spark?.premiumCredit)||!decimal(sogni?.net))throw Error("account_invalid_response");
  const sub=await get(fetcher,"https://api.sogni.ai/v1/subscriptions/status",key),s=sub?.data?.subscription;
  if(typeof s?.active!=="boolean"||!["none","trialing","active","cancel_at_period_end","grace_period","past_due","expired","canceled"].includes(s.status))throw Error("account_invalid_response");
  if(s.active||!["none","expired","canceled"].includes(s.status))return "sogni_subscription_or_trial";
  if(!zero(spark.premiumCredit)||!zero(sogni.net))return "sogni_paid_asset_balance";
  if(!positive(spark.net))return "sogni_no_spark";
  return "sogni_free_eligibility_unverified";
 }
 if(name==="svara"){
  const usage=await get(fetcher,"https://api.kenpathlabs.com/v1/usage",key);
  return freeSvaraUsage(usage,Date.now(),1)?"svara_free_lots_observed":"svara_free_plan_unverified";
 }
 // No inference is needed to validate either credential. Novita's balance can include
 // purchased funds or a credit line; Replicate's account endpoint exposes no free quota.
 if(name==="novita"){
  const d=await get(fetcher,"https://api.novita.ai/openapi/v1/billing/balance/detail",key);
  const fields=["availableBalance","cashBalance","creditLimit","pendingCharges","outstandingInvoices"];
  if(!fields.every(f=>typeof d?.[f]==="string"&&/^-?[0-9]{1,40}$/.test(d[f]))||fields.slice(1).some(f=>d[f].startsWith("-")&&!zero(d[f])))throw Error("account_invalid_response");
  if(positive(d.pendingCharges)||positive(d.outstandingInvoices)||d.availableBalance.startsWith("-")&&!zero(d.availableBalance))return "novita_billing_activity";
  if(positive(d.creditLimit))return "novita_credit_line_present";
  if(positive(d.cashBalance))return "novita_topup_balance_present";
  return positive(d.availableBalance)?"novita_free_credit_origin_unverified":"novita_no_credit";
 }
 if(name==="replicate"){
  const d=await get(fetcher,"https://api.replicate.com/v1/account",key);
  if(!["user","organization"].includes(d?.type)||typeof d.username!=="string"||!d.username.trim()||d.username.length>256)throw Error("account_invalid_response");
  return "replicate_authenticated_quota_unverified";
 }
 // Trial credit balances do not prove renewable quota, commercial-use rights or disabled auto-topups.
 if(["kie","wavespeed","piapi"].includes(name)){
  let amount;
  if(name==="kie"||name==="wavespeed"){
   const d=await get(fetcher,name==="kie"?"https://api.kie.ai/api/v1/chat/credit":"https://api.wavespeed.ai/api/v3/balance",key);
   if(d?.code!==200){if(Number.isInteger(d?.code)&&d.code>=400&&d.code<=599)throw Error("account_http_"+d.code);throw Error("account_invalid_response")}
   amount=name==="kie"?d.data:d.data?.balance;
  }else{
   const d=await get(fetcher,"https://api.piapi.ai/account/info",key,true);
   const v=d?.data??d;amount=v?.equivalent_in_usd??v?.credits?.equivalent_in_usd??v?.remaining_credits?.equivalent_in_usd;
   if(typeof amount==="string"&&decimal(amount))amount=Number(amount);
  }
  if(!Number.isFinite(amount)||amount<0)throw Error("account_invalid_response");
  return name+(amount>0?"_trial_credit_origin_unverified":"_no_credit");
 }
 const d=await get(fetcher,"https://ai-gateway.vercel.sh/v1/credits",key);
 if(!decimal(d?.balance)||!decimal(d.total_used)||!Object.hasOwn(d,"token_pass")||!(d.token_pass===null||typeof d.token_pass==="object"))throw Error("account_invalid_response");
 if(d.token_pass!==null)return "vercel_token_pass_present";
 if(!positive(d.balance))return "vercel_no_credit";
 return "vercel_free_credit_origin_unverified";
}

