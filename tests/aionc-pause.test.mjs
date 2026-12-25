import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {aioncOn} from "../src/aionc-mint.mjs";
import {walletSnapshot} from "../src/wallet-monitor.mjs";
import worker from "../src/worker.mjs";
test("AIONC runs only when it is switched on",()=>{
 assert.equal(aioncOn({}),false);assert.equal(aioncOn({AION_AIONC:"false"}),false);assert.equal(aioncOn({AION_AIONC:"true"}),true);
});
test("while paused the test balance is not read and a check is refused before any work",async()=>{
 const real=globalThis.fetch;let calls=0;globalThis.fetch=async()=>{calls++;throw Error("no network")};
 try{
  await walletSnapshot({});assert.equal(calls,0);
  const env={AION_AIONC:"false"},r=await worker.fetch(new Request("https://a.b/api/aionc-check",{method:"POST",body:"{}"}),env,{waitUntil(){}});
  assert.equal(r.status,404);assert.equal((await r.json()).error,"paused");assert.equal(calls,0);
 }finally{globalThis.fetch=real}
});
test("the trial pages lead to the dashboard while paused",()=>{
 const on=/"AION_AIONC": "true"/.test(fs.readFileSync(new URL("../wrangler.jsonc",import.meta.url),"utf8")),closed=/^\/aionc-/m.test(fs.readFileSync(new URL("../public/_redirects",import.meta.url),"utf8"));
 assert.equal(closed,!on);
});
