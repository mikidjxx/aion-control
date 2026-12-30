import test from 'node:test';
import assert from 'node:assert/strict';
import {database} from './helpers/d1.mjs';
import {visionTeam,freeEyes} from '../src/horde-draw.mjs';
const now=Date.now(),clock=()=>now;
const env=()=>({DB:database(),AION_KILO_MODEL:'nvidia/nemotron-3.5-super-vl:free',AION_KILO_FREE_VERIFIED:'true',AION_KILO_DAILY_LIMIT:'10',AION_KILO_MINUTE_LIMIT:'1',AION_KILO_QUOTA_REVIEWED:'yes'});
const messages={role:'review',input:[{type:'text',text:'review this image'},{type:'image_url',image_url:{url:'data:image/png;base64,abc'}}]};
test('keyless Kilo VLM is admitted with reviewed free quota, and receives the actual image',async()=>{
 const e=env();assert.deepEqual(visionTeam(e),['kilo']);let calls=0;
 const result=await freeEyes(e,messages,JSON.parse,{clock,fetcher:async(url,o)=>{calls++;assert.match(url,/kilo.ai/);assert.equal(o.headers.Authorization,undefined);assert.equal(JSON.parse(o.body).messages[1].content[1].type,'image_url');return Response.json({choices:[{message:{content:'{"voto":8}'}}]})}});
 assert.equal(result.engine,'kilo');assert.equal(calls,1);
 await assert.rejects(freeEyes(e,messages,JSON.parse,{clock,fetcher:()=>{throw Error('must not dispatch')}}),/vision_quota_or_cooldown/);
});
test('after one complete failed lap the circle restarts, respecting sixty seconds',async()=>{
 const e=env(),circle={last:'kilo',failed:true,visited:['kilo'],nextAt:now};let calls=0;
 const fetcher=async()=>{calls++;return Response.json({choices:[{message:{content:'{}'}}]})};
 await assert.rejects(freeEyes(e,messages,JSON.parse,{circle,clock:()=>now-1,fetcher}),/vision_circular_wait/);
 assert.equal(calls,0);assert.equal((await freeEyes(e,messages,JSON.parse,{circle,clock,fetcher})).engine,'kilo');assert.equal(calls,1);
});
test('OpenRouter vision requires zero-spend, registry and unambiguous key; no textual fallback',()=>{
 const e={OPENROUTER_API_KEY:'fake',AION_OPENROUTER_ZERO_SPEND:'confirmed'};
 assert.deepEqual(visionTeam(e),[]);e.AION_D1_ROUTING='yes';assert.deepEqual(visionTeam(e),['openrouter']);
 e.AION_OPENROUTER_KEY='other';assert.deepEqual(visionTeam(e),[]);
});
