import {test} from "node:test";
import assert from "node:assert/strict";
import {authorize} from "./sentinel.mjs";
import {createCortex} from "./cortex.mjs";
test("reject unauthorized work",()=>assert.equal(authorize({kind:"public_analysis"}).allowed,false));
test("empty queue",async()=>assert.equal((await createCortex([]).run([])).status,"no_eligible_job"));
