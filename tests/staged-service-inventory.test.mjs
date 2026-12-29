import test from "node:test";
import assert from "node:assert/strict";
import {stagedServiceInventory} from "../src/staged-service-inventory.mjs";
test("staged services show binding presence only, never secrets or readiness",()=>{
 const env={TRIPO_API_KEY:"secret-fixture",BROWSERBASE_API_KEY:"another-secret",COHERE_API_KEY:" bad "};
 const rows=stagedServiceInventory(env);
 assert.equal(rows.length,9);
 assert.equal(rows.find(r=>r.provider==="tripo").credentialPresent,true);
 assert.deepEqual(rows.find(r=>r.provider==="browserbase").missingBindings,["BROWSERBASE_PROJECT_ID"]);
 assert.equal(rows.find(r=>r.provider==="cohere").credentialPresent,false);
 assert.ok(rows.every(r=>!r.production&&!r.authenticated&&!r.quotaVerified));
 assert.doesNotMatch(JSON.stringify(rows),/secret-fixture|another-secret| bad /);
 assert.equal(stagedServiceInventory({...env,BROWSERBASE_PROJECT_ID:"project-id"}).find(r=>r.provider==="browserbase").credentialPresent,true);
});
