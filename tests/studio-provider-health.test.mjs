import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA,hfPortraitAllowed} from "../src/studio.mjs";
import {mediaCooldown,mediaFailure,mediaSuccess,mediaRestrict,MEDIA_REST_MS} from "../src/studio-provider-health.mjs";
test("three failures pause only the media provider and a failed recheck renews the two-hour pause",async()=>{
 const db=database(),t=Date.UTC(2026,11,29);
 await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));
 assert.equal(await mediaFailure(db,"horde",t),0);
 assert.equal(await mediaFailure(db,"horde",t+30000),0);
 const third=t+60000;
 assert.equal(await mediaFailure(db,"horde",third),third+MEDIA_REST_MS);
 assert.equal(await mediaCooldown(db,"hf_draw"),0);
 assert.equal(await mediaCooldown(db,"native_draw"),0);
 const retry=third+MEDIA_REST_MS;
 assert.equal(await mediaFailure(db,"horde",retry),retry+MEDIA_REST_MS);
 await mediaSuccess(db,"horde");
 assert.equal(await mediaFailure(db,"horde",retry+MEDIA_REST_MS),retry+MEDIA_REST_MS);
});
test("an explicit longer rest cannot be shortened by a retry or a success elsewhere",async()=>{
 const db=database(),t=Date.UTC(2026,11,29);
 await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));
 await mediaFailure(db,"hf_draw",t,4*3600000);
 await mediaSuccess(db,"horde");
 await mediaRestrict(db,"hf_draw",t+30000);
 assert.equal(await mediaCooldown(db,"hf_draw"),t+4*3600000);
 assert.equal(await mediaCooldown(db,"horde"),0);
});

test("the last free HF run goes to a scene unless a chosen reference is mandatory",()=>{
 assert.equal(hfPortraitAllowed(false,1),false);
 assert.equal(hfPortraitAllowed(false,0),false);
 assert.equal(hfPortraitAllowed(false,2),true);
 assert.equal(hfPortraitAllowed(true,1),true);
});
