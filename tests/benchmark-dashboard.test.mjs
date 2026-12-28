import test from "node:test";
import assert from "node:assert/strict";
import {benchmarkDashboard} from "../manager/benchmark-dashboard.mjs";
test("dashboard does not create tables or fabricate scores",async()=>{
 const db={prepare(q){assert.match(q,/sqlite_master/);return {bind(){return this},async first(){return null}}}};
 assert.deepEqual(await benchmarkDashboard(db),{roles:{},individual:[],windowLimit:1000});
});
