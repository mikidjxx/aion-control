import test from "node:test";
import assert from "node:assert/strict";
import {providerSpecialization,studioSpecialty,specializationWeight,teamSpecialty} from "../manager/provider-specialization.mjs";
import {collaborate} from "../manager/complementary.mjs";
import {readiness} from "../manager/routes.mjs";

test("profiles are initial affinities, not permission or capability claims",()=>{
 assert.deepEqual(providerSpecialization("groq"),{primary:"reasoning",secondary:["quality","synthesis"],basis:"initial_preference"});
 assert.equal(providerSpecialization("tavily").primary,"research");
 assert.equal(providerSpecialization("unknown").primary,"general");
 assert.equal(studioSpecialty("disegnatore"),"board");assert.equal(studioSpecialty("voce"),"sound");
 assert.equal(teamSpecialty("critic","script"),"quality");
 assert.ok(specializationWeight("kitani","board")>specializationWeight("groq","board"));
 assert.equal(specializationWeight("kitani","board",{samples:6}),1);
 assert.ok(specializationWeight("kitani","board",{routine:true,dailyCap:5,remainingFraction:.1})<1);
 assert.ok(specializationWeight("kitani","board",{routine:true,dailyCap:5,remainingFraction:.1})>0);
 assert.equal(specializationWeight("groq","reasoning",{samples:6,routine:false,remainingFraction:.1}),1);
});
function mock(name,seen,{enabled=true,zeroCostVerified=true,fail=false,fitsInput}={}){
 return {id:name+":test",enabled,zeroCostVerified,fitsInput,async complete({role}){
  seen.push([name,role.startsWith("You check")?"critic":"solver"]);
  if(fail)throw Error("timeout");
  return role.startsWith("You check")?'{"verdicts":{"A":true},"notes":"ok"}':"proposal";
 }};
}
test("a specialist goes first, an independent reviewer checks, and paid routes are excluded",async()=>{
 const seen=[],p=[mock("kilo",seen),mock("groq",seen),mock("kitani",seen),mock("inferall",seen,{zeroCostVerified:false})];
 const result=await collaborate("design a scene",p,{specialty:"board",cascade:true});
 assert.equal(result.status,"reviewed_proposal");
 assert.deepEqual(seen,[["kitani","solver"],["kilo","critic"]]);
});
test("failed, oversized and quota-scarce specialist routes retain compatible fallback",async()=>{
 const seen=[],p=[mock("kitani",seen,{fitsInput:()=>false}),mock("clod",seen,{fail:true}),mock("groq",seen),mock("kilo",seen)];
 const r=await collaborate("design a scene",p,{specialty:"board",cascade:true});
 assert.equal(r.status,"reviewed_proposal");
 assert.equal(seen[0][0],"clod");assert.equal(seen[1][0],"groq");
 assert.ok(r.trace.some(x=>x.provider==="kitani:test"&&x.status==="skipped"));
 assert.equal(r.calls,3);
 const scarcity=[],s=await collaborate("routine study",[mock("kitani",scarcity),mock("groq",scarcity),mock("kilo",scarcity)],{specialty:"board",routine:true,cascade:true,left:{kitani:.1}});
 assert.equal(s.status,"reviewed_proposal");assert.equal(scarcity[0][0],"groq");
});
test("measured quality overrides the initial specialty",async()=>{
 const seen=[];
 const r=await collaborate("design a scene",[mock("kitani",seen),mock("groq",seen),mock("kilo",seen)],{specialty:"board",cascade:true,scores:{groq:{solver:{n:8,points:8}},kitani:{solver:{n:8,points:1}}}});
 assert.equal(r.status,"reviewed_proposal");assert.equal(seen[0][0],"groq");
});
test("readiness exposes specialties without enabling an unavailable provider",()=>{
 const rows=[{provider:"groq",infrastructure_type:"cloud",enabled:0,eligible:false,successful_calls:0,ok:0}];
 readiness({},rows);
 assert.equal(rows[0].specialization.primaryLabel,"Ragionamento");assert.equal(rows[0].operational,false);
});

test("hard capability gate distinguishes textual plans from actual media",async()=>{
 const {studioCanPerform}=await import("../manager/provider-specialization.mjs");
 const text={capabilities:["analysis","planning","review"]},image={capabilities:["image"]};
 assert.equal(studioCanPerform(text,"disegnatore"),true);
 assert.equal(studioCanPerform(text,"voce"),true);
 assert.equal(studioCanPerform(image,"disegnatore"),false);
 assert.equal(studioCanPerform(text,"image"),false);
 assert.equal(studioCanPerform({capabilities:["analysis"]},"controllore"),false);
 assert.equal(studioCanPerform({capabilities:["analysis"]},"ricercatore"),true);
});
test("recent failed quality reviews demote a historic champion without deleting fallback",async()=>{
 const {studioPerformance,studioRankScore}=await import("../manager/provider-specialization.mjs");
 const stale=[9,9,9,9,9,9,9,9,9,4,4,4],good=[8,8,8];
 assert.ok(studioPerformance(stale).average>0);
 assert.equal(studioPerformance(stale).passes,0);
 assert.equal(studioPerformance(good).passes,3);
 const row={provider:"kitani",ok:10,failed:1,remaining:100,cap:190};
 assert.ok(studioRankScore(row,"disegnatore",stale)<studioRankScore(row,"disegnatore",good));
 assert.ok(studioRankScore(row,"disegnatore",stale)>0);
});
