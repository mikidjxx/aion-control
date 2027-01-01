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
