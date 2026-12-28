import test from "node:test";
import assert from "node:assert/strict";
import {fit} from "../manager/complementary.mjs";
test("role estimates affect only their respective role",()=>{
 const base={p:{}},updated={p:{adaptiveRoles:{critic:0.9,combiner:0.1}}};
 assert.ok(fit(updated,"p","critic")>fit(base,"p","critic"));
 assert.ok(fit(updated,"p","combiner")<fit(base,"p","combiner"));
 assert.equal(fit(updated,"p","solver"),fit(base,"p","solver"));
});
