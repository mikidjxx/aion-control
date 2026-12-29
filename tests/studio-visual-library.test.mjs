import test from "node:test";
import assert from "node:assert/strict";
import {VISUAL_LIBRARY,visualPresets,visualLibrarySummary,storyboardReferences} from "../src/studio-visual-library.mjs";
import {drawingPrompt,motionPrompt,ROLES} from "../src/studio-roles.mjs";
import {make} from "../src/studio.mjs";

test("the library contains at least 150 individually authored unique references, retaining the original groups",()=>{
 const summary=visualLibrarySummary();
 assert.equal(summary.total,151);
 for(const [group,profiles] of Object.entries(VISUAL_LIBRARY)){
  assert.equal(summary.groups[group],profiles.length);
  assert.equal(new Set(profiles.map(p=>p.id)).size,profiles.length);
  assert.equal(new Set(profiles.map(p=>p.guide)).size,profiles.length);
  assert.ok(profiles.every(p=>p.tags.length&&p.tags.every(Boolean)&&p.guide.length>10&&p.guide.length<130));
 }
 for(const [g,ids] of Object.entries({character:["creature","human","robot","fantasy"],environment:["forest","desert","city","ocean","space","interior"],lighting:["night","sunset","storm","day"],camera:["close","wide","action"],motion:["chase","dialogue","flight","quiet"],effects:["rain","dust","magic","snow"]})){
  for(const id of ids)assert.ok(VISUAL_LIBRARY[g].some(p=>p.id===id),id);
 }
});
test("references follow explicit scene content and framing without unrelated effects",()=>{
 const scene={disegno:"A velociraptor in a rainforest at sunset amid dust",moto:"It sprints along the path",inquadratura:"wide shot",chi:[]};
 const v=visualPresets(scene);
 assert.deepEqual(Object.fromEntries(Object.entries(v).map(([k,p])=>[k,p.id])),{character:"dinosaur",environment:"rainforest",lighting:"sunset",camera:"wide",motion:"sprint",effects:"dust"});
 assert.deepEqual(visualPresets({disegno:"a plain shape",moto:"none"}),{});
 assert.equal(visualPresets({disegno:"a creature inside a cave"},"città").environment.id,"cave");
 assert.equal(visualPresets({disegno:"La donna nella città",moto:"corre"}).environment.id,"city");
 const drawing=drawingPrompt(scene,{}),motion=motionPrompt(scene,{});
 assert.match(drawing,/stable species anatomy/);assert.match(drawing,/dense canopy layers/);assert.match(drawing,/dust trails/);
 assert.match(motion,/readable acceleration/);assert.doesNotMatch(motion,/dust trails|dense canopy layers/);
 assert.doesNotMatch(drawing,/readable acceleration/);
});
test("closeup preserves framing and does not add a full-body motion cue",()=>{
 const scene={disegno:"Nina in forest",moto:"She runs forward",inquadratura:"close-up",chi:["Nina"]};
 const prompt=motionPrompt(scene,{});
 assert.match(prompt,/head stays large and whole/);assert.doesNotMatch(prompt,/grounded foot contact/);
 assert.match(prompt,/expressive facial framing/);
});
test("only bounded, relevant hints enter the storyboard writer; its source and checkpoint identity stay intact",async()=>{
 const input={luogo:"foresta",copione:{battute:Array.from({length:5},(_,i)=>({chi:"Nina",testo:"Run through the jungle "+i}))}};
 const refs=storyboardReferences(input.copione.battute,input.luogo);
 assert.ok(new TextEncoder().encode(JSON.stringify(refs)).length<=360);assert.ok(refs.environment);
 let observed;
 const desk={room:()=>true,elapsed:()=>0,ask:async(role,instruction,given)=>{
  if(role==="controllore")return {engine:"critic",value:{mark:9,defects:[]}};
  observed=given;
  assert.match(instruction,/riferimenti_visivi/);
  return {engine:"writer",value:{scene:input.copione.battute.map((_,i)=>({inquadratura:i%2?"wide shot":"low angle",chi:["Nina"],disegno:"Nina runs quickly through the deep layered trees while amber light shines behind her",moto:"She leaps over the fallen branch and lands beside the tree"}))}};
 }};
 await make(desk,{},"disegnatore",input,{rounds:1});
 assert.deepEqual(observed.riferimenti_visivi,refs);assert.deepEqual(observed.copione,input.copione);assert.equal(input.riferimenti_visivi,undefined);
});
