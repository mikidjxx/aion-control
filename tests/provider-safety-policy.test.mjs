import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {scoutKey} from "../manager/scout-providers.mjs";
import {researchKey,isResearchService} from "../manager/research-services.mjs";
const read=f=>JSON.parse(readFileSync(new URL("../"+f,import.meta.url),"utf8"));
test("the safety policy says what the published configuration really does",()=>{
 const policy=read("integrations/provider-safety-policy.json"),{vars}=read("wrangler.jsonc");
 assert.equal(policy.default,"deny");assert.equal(policy.paidFallback,false);
 for(const [name,p] of Object.entries(policy.providers)){
  const env={...vars,["AION_"+name.toUpperCase()+"_KEY"]:"fake-key"};
  assert.equal(!!(isResearchService(name)?researchKey(env,name):scoutKey(env,name)),p.enabled,name);
 }
 assert.equal(policy.providers.modal.gpu,false);
});
test("Talos reads the secret under the name saved on Cloudflare",()=>{
 const {vars}=read("wrangler.jsonc");
 assert.equal(scoutKey({...vars,"TALOS-API-KEY":"fake-key"},"talos"),"fake-key");
});
