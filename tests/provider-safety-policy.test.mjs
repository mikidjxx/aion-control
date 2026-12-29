import test from "node:test";
import {expandProviderConfig} from "../src/worker.mjs";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {scoutKey} from "../manager/scout-providers.mjs";
import {researchKey,isResearchService} from "../manager/research-services.mjs";
const read=f=>JSON.parse(readFileSync(new URL("../"+f,import.meta.url),"utf8"));
test("the safety policy says what the published configuration really does",()=>{
 const policy=read("integrations/provider-safety-policy.json"),vars=expandProviderConfig(read("wrangler.jsonc").vars);
 assert.equal(policy.default,"deny");assert.equal(policy.paidFallback,false);
 for(const [name,p] of Object.entries(policy.providers)){
  const env={...vars,["AION_"+name.toUpperCase()+"_KEY"]:"fake-key"};
  assert.equal(!!(isResearchService(name)?researchKey(env,name):scoutKey(env,name)),p.enabled,name);
 }
 assert.equal(policy.providers.modal.gpu,false);
});
test("Talos reads the secret under the name saved on Cloudflare",()=>{
 const vars=expandProviderConfig(read("wrangler.jsonc").vars);
 assert.equal(scoutKey({...vars,"TALOS-API-KEY":"fake-key"},"talos"),"fake-key");
});

test("compact config preserves explicit overrides and ignores unrelated keys",()=>{
 const env=expandProviderConfig({AION_PROVIDER_CONFIG:{AION_GROQ_ZERO_SPEND:"confirmed",AION_KILO_MODEL:"free",AION_PAID_API:"true"},AION_GROQ_ZERO_SPEND:"no"});
 assert.equal(env.AION_GROQ_ZERO_SPEND,"no");assert.equal(env.AION_KILO_MODEL,"free");assert.equal(env.AION_PAID_API,undefined);
});
