import {test} from "node:test";
import assert from "node:assert/strict";
import {createExecutor} from "./executor.mjs";
test("reject unauthorized job without telemetry",async()=>assert.equal((await createExecutor([]).run({})).status,"rejected"));
