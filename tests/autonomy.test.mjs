import test from "node:test";
import assert from "node:assert/strict";
import {autonomousPlan,nextStep} from "../src/autonomy.mjs";
test("paused brain does not research",()=>assert.equal(autonomousPlan({paused:true}).action,"idle"));
test("local planning needs no inference service",()=>{const p=autonomousPlan({sources:["a","b","c","d"],slot:3});assert.equal(p.action,"research");assert.ok(p.sources.length<=3);assert.equal(p.externalWrites,false)});
test("empty evidence does not imply earnings",()=>{const p=nextStep([]);assert.equal(p.action,"retry_next_cycle");assert.equal(p.paid,false)});
