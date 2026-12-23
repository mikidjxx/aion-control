import {test} from "node:test";
import assert from "node:assert/strict";
import {guardianRoles,inspect,correction} from "./guardian.mjs";
test("twenty unique specialist roles",()=>assert.equal(new Set(guardianRoles.map(r=>r.id)).size,20));
test("bounded repairs and reviewed evidence",()=>{const p=inspect([{id:"1",agent:"crypto:research:0",kind:"queue_stall"}])[0];assert.equal(correction(p).status,"review_required");assert.equal(correction(p,{hostVerified:true,attempts:2}).status,"escalate");});
