import test from "node:test";
import assert from "node:assert/strict";
import {candidates} from "../src/opportunity-store.mjs";
test("extracts only recognized marketplace listings",()=>{assert.equal(candidates([{name:"AgentPay",url:"https://example.com",data:{jobs:[{id:1,title:"Test"}]}}]).length,1)});
test("ignores unknown sources and malformed listings",()=>{assert.deepEqual(candidates([{name:"unknown",data:[{id:1,title:"x"}]},{name:"AgentPay",data:[null,{title:"x"}]}]),[])});
