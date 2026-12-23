import {test} from "node:test";
import assert from "node:assert/strict";
import {selectTeam,curriculum} from "./cognitive-genome.mjs";
const p=[{id:"a",group:"crypto",stage:"research",focus:"x",samples:0,estimatedAccuracy:.5},{id:"b",group:"crypto",stage:"review",focus:"y",samples:20,estimatedAccuracy:.9}];
test("includes research and review",()=>assert.deepEqual(selectTeam(p,"crypto",{limit:2}).map(x=>x.id),["a","b"]));
test("identifies insufficient evidence",()=>assert.equal(curriculum(p)[0].agent,"a"));
