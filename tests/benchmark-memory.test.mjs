import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {ensureBenchmarkMemory,recordBenchmark,recentBenchmarks} from "../manager/benchmark-memory.mjs";
test("benchmark memory stores measurements without raw answers and deduplicates",async()=>{
 const sql=new DatabaseSync(":memory:");
 const db={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:()=>s.run(...p),all:()=>({results:s.all(...p)})}}};
 await ensureBenchmarkMemory(db);
 const row={id:"one",provider:"test",model:"m",fixture:"logic-1",answer:"22",latencyMs:12,tokens:8,observedAt:100};
 await recordBenchmark(db,row);await recordBenchmark(db,row);
 const rows=await recentBenchmarks(db,"test","m");
 assert.equal(rows.length,1);assert.equal(rows[0].score,100);assert.equal(rows[0].tokens,8);assert.equal(rows[0].answer,undefined);
 await assert.rejects(recordBenchmark(db,{...row,latencyMs:-1}));
 assert.equal((await recentBenchmarks(db,"other","m")).length,0);
 sql.close();
});
