import test from "node:test";
import assert from "node:assert/strict";
import {sources,research} from "../src/knowledge.mjs";
test("22 registered HTTPS sources",()=>{assert.equal(Object.keys(sources).length,22);for(const source of Object.values(sources))assert.equal(new URL(source("test & query")).protocol,"https:")});
test("unknown sources do not trigger requests",async()=>assert.deepEqual(await research("test",["unknown"],{fetcher:()=>{throw Error("unexpected request")}}),[]));
test("source failure is reported without fabricated data",async()=>{const r=await research("test",["github"],{fetcher:async()=>new Response("",{status:429})});assert.equal(r[0].status,429);assert.equal(r[0].data,undefined)});
