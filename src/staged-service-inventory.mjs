import {toolAssignment} from "../manager/provider-specialization.mjs";
// Credential presence is not authentication, quota, licence or production readiness.
// These staged tools cannot be invoked through this module; no requests or D1 writes.
const entries=[
 ["browserbase","browser",["BROWSERBASE_API_KEY"],"interactive_browser_minutes_and_agent_model_spend_unverified"],
 ["browserless","browser",["BROWSERLESS_API_KEY"],"account_plan_and_units_unverified"],
 ["daytona","sandbox",["DAYTONA_API_KEY"],"compute_credit_and_billing_unverified"],
 ["cohere","inference",["COHERE_API_KEY"],"trial_key_and_production_licence_unverified"],
 ["youtube","metadata",["YOUTUBE_API_KEY"],"project_quota_and_api_restrictions_unverified"],
 ["e2b","sandbox",["E2B_API_KEY"],"one_time_credit_and_billing_unverified"],
 ["shotstack","render",["SHOTSTACK_API_KEY"],"production_credit_origin_and_billing_unverified"],
 ["shotstack_sandbox","render",["SHOTSTACK_SANDBOX_API_KEY"],"sandbox_entitlement_and_licence_unverified"],
 ["tripo","3d",["TRIPO_API_KEY"],"api_wallet_separate_from_studio"]
];
const present=v=>typeof v==="string"&&v.length>0&&v.length<=2048&&v.trim()===v&&!/[\s\x00-\x1f\x7f]/.test(v);
export function stagedServiceInventory(env={},registered=[]){
 return entries.map(([provider,kind,bindings,reason])=>{
  const missingBindings=bindings.filter(n=>!present(env[n])&&!(provider==="browserbase"&&present(env.AION_BROWSERBASE_KEY)));
  const assignment=toolAssignment(provider);
  const linkedRoutes=assignment.routes.map(name=>{const row=registered.find(r=>r.provider===name);return {provider:name,state:row?.diagnostic?.status??row?.status??"not_registered",ready:row?.ready===true}});
  return {provider,kind,...assignment,linkedRoutes,bindings:[...bindings],missingBindings,credentialPresent:missingBindings.length===0,production:false,authenticated:false,quotaVerified:false,state:missingBindings.length?"credential_missing":"preflight_required",reason};
 });
}
