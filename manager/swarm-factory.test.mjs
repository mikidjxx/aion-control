import {test} from "node:test";
import assert from "node:assert/strict";
import {roles,planRound} from "./swarm-factory.mjs";
test("100 distinct logical roles",()=>{assert.equal(roles.length,100);assert.equal(new Set(roles.map(r=>r.id)).size,100);});
test("bounded rotation",()=>{assert.equal(planRound("crypto",9).length,2);assert.equal(planRound("crypto",9)[1].id,"crypto:research:0");});
