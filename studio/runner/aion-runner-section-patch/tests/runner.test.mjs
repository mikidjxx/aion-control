import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { createMemoryStore, addJob, handleRunner } from "../src/runner.mjs";
const { muxMp4 } = createRequire(import.meta.url)("../public/mp4-muxer.js");

const auth = async () => true;
const manifest = { schema: "aion-runner-job/1", job_id: "arena-shot2-benchmark-v1" };
function mp4Bytes() {
  return muxMp4({ width: 720, height: 1280, fps: 30,
    avcC: new Uint8Array([1, 100, 0, 40, 255, 225, 0, 0]),
    samples: [{ data: new Uint8Array([0,0,0,2,0x65,0x88]), keyframe: true, durationUs: 33333 },
              { data: new Uint8Array([0,0,0,1,0x41]), keyframe: false, durationUs: 33333 }] });
}
async function setup(opts = {}) {
  const store = createMemoryStore();
  await addJob(store, manifest);
  const deps = { store, authDashboard: auth, ...opts };
  const jobRes = await handleRunner(new Request("https://x/api/runner/jobs/arena-shot2-benchmark-v1"), deps);
  return { store, deps, job: await jobRes.json() };
}
function uploadReq(job, token, bytes = mp4Bytes(), hash = job.manifest_sha256) {
  const form = new FormData();
  form.set("job_id", manifest.job_id); form.set("manifest_sha256", hash);
  form.set("report_json", JSON.stringify({ schema: "aion-runner-report/1" }));
  form.set("video_mp4", new Blob([bytes], { type: "video/mp4" }), "x.mp4");
  return new Request("https://x/api/runner/upload", { method: "POST", body: form,
    headers: { Authorization: "Bearer " + token } });
}

test("muxer: ftyp/moov faststart prima di mdat, stco punta ai sample", () => {
  const mp4 = mp4Bytes();
  const s = Buffer.from(mp4).toString("latin1");
  assert.equal(s.slice(4, 8), "ftyp");
  assert.ok(s.indexOf("moov") < s.indexOf("mdat"), "faststart");
  const stcoAt = s.indexOf("stco");
  const chunkOffset = Buffer.from(mp4).readUInt32BE(stcoAt + 4 + 4 + 4);
  assert.equal(chunkOffset, s.indexOf("mdat") + 4);
});

test("jobs richiede auth dashboard", async () => {
  const store = createMemoryStore();
  const r = await handleRunner(new Request("https://x/api/runner/jobs"),
    { store, authDashboard: async () => false });
  assert.equal(r.status, 401);
});

test("upload ok in quarantena, token monouso, secondo uso 401/409", async () => {
  const { deps, job } = await setup();
  const r = await handleRunner(uploadReq(job, job.upload_token), deps);
  assert.equal(r.status, 200);
  assert.equal((await r.json()).status, "qa_quarantine");
  const again = await handleRunner(uploadReq(job, job.upload_token), deps);
  assert.equal(again.status, 401);
});

test("hash manifest errato 422, token non consumato", async () => {
  const { deps, job } = await setup();
  assert.equal((await handleRunner(uploadReq(job, job.upload_token, mp4Bytes(), "0".repeat(64)), deps)).status, 422);
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), deps)).status, 200);
});

test("troppo grande 413 e non-mp4 422", async () => {
  const { deps, job } = await setup({ maxBytes: 10 });
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), deps)).status, 413);
  const s2 = await setup();
  assert.equal((await handleRunner(uploadReq(s2.job, s2.job.upload_token, new Uint8Array(32)), s2.deps)).status, 422);
});

test("token scaduto 401", async () => {
  const store = createMemoryStore(); await addJob(store, manifest);
  const deps = { store, authDashboard: auth, now: 0 };
  const job = await (await handleRunner(new Request("https://x/api/runner/jobs/arena-shot2-benchmark-v1"), deps)).json();
  const late = { ...deps, now: 16 * 60 * 1000 };
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), late)).status, 401);
});
