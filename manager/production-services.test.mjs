import test from "node:test";
import assert from "node:assert/strict";
import {identity,identities} from "./identity.mjs";
test("logical roles are unique and advisory only",()=>{const r=identities();assert.equal(r.length,150);assert.equal(new Set(r.map(x=>x.id)).size,r.length);assert.ok(r.every(x=>!x.externalExecutionAuthorized));assert.equal(identity("unknown"),null);});
