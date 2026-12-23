import {test} from "node:test";
import assert from "node:assert/strict";
import {resilient} from "./resilience.mjs";
test("cooldown blocks repeated calls",async()=>{let t=0,calls=0;const p=resilient({id:"x",complete:async()=>{calls++;throw Error("failure");}},{now:()=>t});await assert.rejects(p.complete({}));await assert.rejects(p.complete({}));await assert.rejects(p.complete({}));assert.equal(calls,2);t=300001;await assert.rejects(p.complete({}));assert.equal(calls,3);});
