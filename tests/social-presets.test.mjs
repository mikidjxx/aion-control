import test from "node:test";
import assert from "node:assert/strict";
import {CONTENT_TYPES,normalizeHashtags,presetHashtags,captionFor,socialPack,validateSocial,SOCIAL_PRESETS}
 from "../src/social-presets.mjs";

test("preset hashtag sets cover arena, racing, prehistoric, brand and viral in EN and IT",()=>{
 assert.deepEqual(CONTENT_TYPES.map(c=>c.id),["arena","racing","prehistoric","brand","viral"]);
 for(const c of CONTENT_TYPES)for(const lang of ["en","it"]){
  assert.ok(c.hashtags[lang].length>=8,c.id+" "+lang);
  assert.ok(c.hashtags[lang].includes("#aivideo"));
  assert.ok(c.hashtags[lang].every(t=>t.startsWith("#")&&!t.includes(" ")));
 }
 assert.ok(presetHashtags("prehistoric","en").includes("#whoeatstonight"));
 assert.ok(presetHashtags("arena","it").includes("#mostri"));
 assert.match(SOCIAL_PRESETS.note,/Nessuna promessa di viralità/);
});

test("platform presets respect counts and platform extras, keeping AI disclosure",()=>{
 const tt=presetHashtags("arena","en","tiktok");
 assert.equal(tt.length,6);assert.ok(tt.includes("#fyp"));assert.ok(tt.includes("#aivideo"));
 const ig=presetHashtags("racing","en","instagram");
 assert.equal(ig.length,10);assert.ok(ig.includes("#reels"));
 const yt=presetHashtags("viral","en","youtube");
 assert.equal(yt.length,5);assert.ok(yt.includes("#shorts"));assert.ok(yt.includes("#aivideo"));
});

test("hashtags normalize, dedupe and stay editable",()=>{
 assert.deepEqual(normalizeHashtags("Arena, #arena #Mostri! fyp"),["#arena","#mostri","#fyp"]);
 assert.deepEqual(normalizeHashtags(["#AION","aion","#cartoon"]),["#aion","#cartoon"]);
});

test("caption generator builds ready-to-post text per platform",()=>{
 const tt=captionFor({title:"Caveman vs Gorilla",contentType:"arena",lang:"en",platform:"tiktok"});
 assert.match(tt.text,/Caveman vs Gorilla/);assert.match(tt.text,/Made with AI\./);
 assert.match(tt.text,/Who should fight next/);assert.ok(tt.hashtags.length<=6);
 const yt=captionFor({title:"WHO EATS TONIGHT? Ep.1",contentType:"prehistoric",lang:"en",platform:"youtube"});
 assert.match(yt.title,/#shorts$/);assert.match(yt.text,/#whoeatstonight|#shorts/);
 const it=captionFor({title:"Chi mangia stasera?",contentType:"prehistoric",lang:"it",platform:"instagram"});
 assert.match(it.text,/Video generato con IA\./);assert.match(it.text,/#chimangiastasera|#cavernicoli/);
 // Hashtag modificati dall'utente vincono sul preset.
 const custom=captionFor({title:"X",platform:"tiktok",hashtags:["#mio","#tag"]});
 assert.ok(custom.hashtags.includes("#mio"));assert.ok(custom.hashtags.includes("#aivideo"));
});

test("social pack stores choice plus captions only for chosen channels; validation is strict",()=>{
 const pack=socialPack({title:"Arena Ep.2",contentType:"arena",lang:"en",channels:["tiktok","youtube"]});
 assert.equal(pack.contentType,"arena");assert.deepEqual(Object.keys(pack.captions),["tiktok","youtube"]);
 assert.ok(pack.hashtags.includes("#humansvsmonsters"));
 const def=validateSocial(null,{title:"Default",channels:["instagram"]});
 assert.equal(def.lang,"en");assert.ok(def.captions.instagram);
 assert.throws(()=>validateSocial({contentType:"boh"}),/Invalid content type/);
 assert.throws(()=>validateSocial({lang:"fr"}),/Invalid social language/);
 assert.throws(()=>validateSocial({hashtags:["!!!"]}),/Invalid hashtags/);
});
