import test from "node:test";
import assert from "node:assert/strict";
import {generatePublishMetadata,isTmpName,metadataReady} from "../src/publish-metadata.mjs";
test("tmp filename never leaks, bunny metadata complete",()=>{
 const m=generatePublishMetadata({id:1,title:"tmp9agjxtm4",filename:"tmp9agjxtm4.mp4",note:"coniglio castello"});
 assert.equal(isTmpName("tmp9agjxtm4"),true);
 assert.ok(!JSON.stringify(m).includes("tmp9agjxtm4"));
 assert.match(m.title,/Bunny/);assert.equal(m.audience.madeForKids,false);
 assert.equal(m.aiDisclosure.required,true);assert.ok(metadataReady(m));
 assert.ok(m.platforms.youtube.hashtags.split(" ").length<=8);
 assert.ok(m.platforms.tiktok.hashtags.split(" ").length<=10);
});
test("dino volcano metadata",()=>{
 const m=generatePublishMetadata({id:2,title:"La corsa nel vulcano",note:"dinosauri triceratopo lava"});
 assert.match(m.title,/Dino Race/);assert.match(m.cleanFilename,/\.mp4$/);
 assert.ok(m.thumbnail.text.length>0);assert.ok(m.pinnedComment.length>0);
});
test("orbit episode title specific English + manual upload ready",()=>{
 const m=generatePublishMetadata({id:11,title:"Ep.11 Pianeta Calamite",filename:"ep11.mp4",note:"astronauta pianeta calamite criceto"});
 assert.match(m.title,/Magnet Planet/);assert.match(m.title,/Ep\. 11/);
 assert.ok(!/Pianeta|Calamite/.test(m.title));
 assert.equal(m.platforms.youtube.uploadUrl,"https://www.youtube.com/upload");
 assert.equal(m.platforms.tiktok.uploadUrl,"https://www.tiktok.com/upload");
 assert.ok(metadataReady(m));
 const m2=generatePublishMetadata({id:12,title:"Ep.12 Pianeta Ombrelli",note:"astronauta ombrelli"});
 assert.match(m2.title,/Umbrella Planet/);assert.notEqual(m.title,m2.title);
});
