import test from "node:test";
import assert from "node:assert/strict";
import {rankSources} from "../src/learning.mjs";
test("reliable source ranks first",()=>assert.deepEqual(rankSources(["bad","good"],[{summary:JSON.stringify({sources:[{source:"bad",ok:false},{source:"good",ok:true}]})}]),["good","bad"]));
test("no history preserves available sources",()=>assert.deepEqual(rankSources(["a","b"],[]),["a","b"]));
