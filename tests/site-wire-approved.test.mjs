import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const read=p=>readFileSync(new URL("../"+p,import.meta.url),"utf8");
test("cablaggio approvato: honesty index/worker, youtube 3h, login rotante",()=>{
 const html=read("public/index.html"),worker=read("src/worker.mjs"),chan=read("src/channel-stats.mjs");
 assert.ok(html.includes('data-do="notifications"')&&html.includes('data-do="help"'),"topbar non morta");
 assert.ok(html.includes("(c.service??c.id)===id"),"stats shape service");
 assert.ok(html.includes("post.metrics.views"),"perf metrics.views");
 assert.ok(html.includes("Pacchetto pronto da caricare a mano"));
 assert.ok(!html.includes("Metti in coda sui canali")&&!html.includes("Buffer o upload manuale"));
 assert.ok(html.includes("login-orbit"),"login simbolo rotante");
 assert.ok(worker.includes("youtubeTick")&&worker.includes("authDecision"),"worker youtube+auth");
 assert.ok(chan.includes("youtubeSnapshot")&&chan.includes("youtube,"),"channel-stats youtube");
});
