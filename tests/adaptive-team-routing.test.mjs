import test from "node:test";
import assert from "node:assert/strict";
import {fit} from "../manager/complementary.mjs";
test("adaptive evidence only affects solver and preserves quota penalty",()=>{
 const base={p:{solver:{n:4,points:2}}},better={p:{...base.p,adaptiveSolver:0.9}};
 assert.ok(fit(better,"p","solver")>fit(base,"p","solver"));
 assert.equal(fit(better,"p","critic"),fit(base,"p","critic"));
 assert.ok(fit(better,"p","solver",0)<fit(better,"p","solver",1));
});
