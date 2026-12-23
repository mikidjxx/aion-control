import {test} from "node:test";
import assert from "node:assert/strict";
import {createBus} from "./neural-bus.mjs";
test("shares reference between known agents",()=>{const b=createBus(["a","b"]);b.publish({from:"a",to:"b",topic:"test",experienceId:"1"});assert.equal(b.receive("b").experienceId,"1");assert.equal(b.receive("b"),null);});
test("rejects unknown sender",()=>assert.throws(()=>createBus(["a"]).publish({from:"x",to:"a",topic:"t",experienceId:"1"})));
