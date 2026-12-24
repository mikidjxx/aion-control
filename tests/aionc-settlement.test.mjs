import test from "node:test";
import assert from "node:assert/strict";
import {settlement} from "../aionc/settlement.mjs";
const rows=[{id:"genesis-aionc-v1",account:"owner",units:5000000000,reason:"genesis"},{id:"activity:1",account:"owner",units:1000000,reason:"productive_agent_cycle"}];
test("sums the registry and ignores row order",()=>{
 const a=settlement(rows);
 assert.equal(a.registryUnits,"5001000000");
 assert.match(a.registryHash,/^0x[0-9a-f]{64}$/);
 assert.deepEqual(settlement([...rows].reverse()),a);
});
test("any changed row changes the fingerprint",()=>{
 assert.notEqual(settlement(rows).registryHash,settlement([rows[0],{...rows[1],reason:"verified_payment"}]).registryHash);
});
test("refuses repeated ids, bad units and an empty registry",()=>{
 assert.throws(()=>settlement([rows[0],rows[0]]),/repeated/);
 assert.throws(()=>settlement([{...rows[0],units:1.5}]),/units/);
 assert.throws(()=>settlement([]),/empty/);
});
