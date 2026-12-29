import test from "node:test";
import assert from "node:assert/strict";
import {retryAfterMs,providerHttpError} from "../manager/provider-retry.mjs";
import {restAfter} from "../manager/accounting.mjs";
test("provider retry instructions cannot shorten local safety windows",()=>{
 const response=(status,value)=>new Response(null,{status,headers:{"Retry-After":value}});
 assert.equal(restAfter(providerHttpError(response(429,"7200"))).backoff,7200000);
 assert.equal(restAfter(providerHttpError(response(503,"10800"))).backoff,10800000);
 assert.equal(restAfter(providerHttpError(response(429,"30"))).backoff,900000);
 assert.equal(restAfter(providerHttpError(response(403,"7200"))).backoff,0);
 const now=Date.parse("2026-12-29T12:00:00Z");
 assert.equal(retryAfterMs(response(429,"Tue, 29 Dec 2026 14:00:00 GMT"),now),7200000);
 assert.equal(retryAfterMs(response(429,"-1"),now),0);
 assert.equal(retryAfterMs(response(429,"invalid"),now),0);
});
