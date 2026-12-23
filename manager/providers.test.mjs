import {test} from "node:test";
import assert from "node:assert/strict";
import {localProvider} from "./providers.mjs";
test("disabled by default",async()=>{const p=localProvider({id:"a",model:"local"});assert.equal(p.zeroCostVerified,false);await assert.rejects(p.complete({}));});
test("local inference request",async()=>{const p=localProvider({id:"a",model:"local",enabled:true,zeroCostVerified:true,fetchImpl:async(url,opts)=>{assert.equal(url,"http://127.0.0.1:11434/api/chat");assert.equal(JSON.parse(opts.body).stream,false);return {ok:true,json:async()=>({message:{content:"answer"}})};}});assert.equal(await p.complete({role:"planner",input:"test",maxTokens:100}),"answer");});
