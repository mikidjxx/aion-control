import test from "node:test";
import assert from "node:assert/strict";
import {contracts} from "../manager/provider-contracts.mjs";

const cap=n=>Math.floor(n*95/100);
test("Known daily and minute budgets retain at least five percent headroom",()=>{
 for(const [name,{official:o,aion:a}] of Object.entries(contracts)){
  for(const k of ["day","minute","tokensDay","neuronsDay"]){
   if(Number.isFinite(o[k])&&o[k]>0){
    assert.ok(Number.isFinite(a[k]),name+" missing "+k);
    assert.ok(a[k]<=cap(o[k]),name+" exceeds 95% "+k);
   }
  }
 }
});
test("Daily pilot budgets preserve monthly and hourly headroom",()=>{
 for(const [name,{official:o,aion:a}] of Object.entries(contracts)){
  for(const [official,local,factor] of [["tokensMonth","tokensDay",31],["creditsMonth","day",31],["requestsMonth","day",31],["hour","minute",60]]){
   if(Number.isFinite(o[official])&&o[official]>0){
    assert.ok(Number.isFinite(a[local]),name+" missing "+local);
    assert.ok(a[local]*factor<=cap(o[official]),name+" exceeds 95% "+official);
   }
  }
 }
});
