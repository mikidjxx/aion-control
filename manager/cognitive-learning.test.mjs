import {test} from "node:test";
import assert from "node:assert/strict";
import {rankStrategies} from "./cognitive-learning.mjs";
test("learns from own reviewed outcomes",()=>assert.equal(rankStrategies("a",["x","y"],[{agent:"a",strategy:"x",n:10,wins:10},{agent:"a",strategy:"y",n:10,wins:0}])[0].strategy,"x"));
test("uses peer experience as bounded prior",()=>assert.equal(rankStrategies("a",["x","y"],[{agent:"b",strategy:"y",n:10,wins:10}])[0].strategy,"y"));
