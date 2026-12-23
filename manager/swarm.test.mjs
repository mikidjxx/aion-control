import {test} from "node:test";
import assert from "node:assert/strict";
import {swarm} from "./swarm.mjs";
test("no execution with insufficient providers",async()=>{const r=await swarm("task",[]);assert.equal(r.status,"insufficient_providers");assert.equal(r.executionAuthorized,false);});
test("reject empty task",async()=>{await assert.rejects(swarm("",[]));});
