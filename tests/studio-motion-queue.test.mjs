import test from "node:test";
import assert from "node:assert/strict";
import {motionQueueEnabled,motionQueueDecision,MOTION_DEADLINE} from "../src/studio-motion-queue.mjs";
const now=Date.now();
test("only configured zero-price window enters Agnes queue",()=>{const env={VIDEO:{},AGNES_API_KEY:"secret"};assert.equal(motionQueueEnabled(env,now,now+1),true);assert.equal(motionQueueEnabled(env,now,now),false);assert.equal(motionQueueEnabled({VIDEO:{}},now,now+1),false)});
test("a submitted scene is never duplicated; camera fallback is separate",()=>{assert.equal(motionQueueDecision(null,now,true),"submit");for(const state of ["asking","moving","making","waiting"])assert.equal(motionQueueDecision({state,created_at:now},now,true),"wait");assert.equal(motionQueueDecision({state:"failed"},now,true),"camera");assert.equal(motionQueueDecision({state:"ready"},now,true),"camera")});
test("only inactive pending jobs retire at bounded deadline",()=>{for(const state of ["waiting","making"]){assert.equal(motionQueueDecision({state,created_at:now-MOTION_DEADLINE},now,true),"retire");assert.equal(motionQueueDecision({state,created_at:now-MOTION_DEADLINE},now,false),"wait")}for(const state of ["asking","moving"])assert.equal(motionQueueDecision({state,created_at:now-MOTION_DEADLINE},now,true),"wait")});
