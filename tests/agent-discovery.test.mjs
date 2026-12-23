import test from "node:test";
import assert from "node:assert/strict";
import {agentQuery,publicLeads} from "../src/agent-discovery.mjs";
test("queries rotate across agent cycles",()=>{assert.notEqual(agentQuery("Crypto Work",0),agentQuery("Crypto Work",5));assert.equal(agentQuery("Crypto Work",0),agentQuery("Crypto Work",15));});
test("only explicit public bounty signals become unverified leads",()=>{
 const results=[{name:"githubissues",data:{items:[{id:1,title:"Paid bounty",html_url:"https://github.com/example/project/issues/1"},{id:2,title:"Normal issue",html_url:"https://github.com/example/project/issues/2"},{id:3,title:"Reward",html_url:"https://example.com/issues/3"}]}}];
 assert.equal(publicLeads("Crypto Work",results).length,1);
 assert.equal(publicLeads("Dust & Rewards",results).length,0);
});
