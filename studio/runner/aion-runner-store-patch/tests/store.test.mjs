import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { createD1Store, createKVStore, createMemoryStoreAsync, storeFromEnv }
  from "../src/runner-store.mjs";
import { addJob, handleRunner } from "../src/runner-async.mjs";
import { createRouter } from "../src/worker-routing.mjs";

// Fake D1 su SQLite vero: stessa semantica prepare/bind/run/first/all + meta.changes.
function fakeD1() {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(new URL("../migrations/0001_runner_store.sql", import.meta.url), "utf8"));
  return {
    prepare(sql) {
      let binds = [];
      const stmt = {
        bind(...b) { binds = b; return stmt; },
        async run() { const r = db.prepare(sql).run(...binds);
                      return { meta: { changes: Number(r.changes) } }; },
        async first() { return db.prepare(sql).get(...binds) ?? null; },
        async all() { return { results: db.prepare(sql).all(...binds) }; },
      };
      return stmt;
    },
  };
}
function fakeKV() {
  const map = new Map();
  return {
    async get(k) { return map.get(k) ?? null; },
    async put(k, v) { map.set(k, v); },
    async list({ prefix }) {
      return { keys: [...map.keys()].filter(k => k.startsWith(prefix)).map(name => ({ name })) };
    },
  };
}
const auth = async () => true;
const manifest = { schema: "aion-runner-job/1", job_id: "arena-shot2-benchmark-v1" };
const mp4 = () => { const b = new Uint8Array(64); b.set([0,0,0,24], 0);
  b.set([... "ftyp"].map(c => c.charCodeAt(0)), 4); return b; };
const sink = () => { const puts = [];
  return { puts, async put(jobId, bytes, sha) { puts.push({ jobId, n: bytes.length, sha });
                                                 return `q/${jobId}/${sha}.mp4`; } }; };
async function setup(store, extra = {}) {
  await addJob(store, manifest, 1000);
  const deps = { store, authDashboard: auth, videoSink: sink(), now: 1000, ...extra };
  const job = await (await handleRunner(
    new Request("https://x/api/runner/jobs/arena-shot2-benchmark-v1"), deps)).json();
  return { deps, job };
}
function uploadReq(job, token, bytes = mp4(), hash = job.manifest_sha256) {
  const form = new FormData();
  form.set("job_id", manifest.job_id); form.set("manifest_sha256", hash);
  form.set("report_json", JSON.stringify({ schema: "aion-runner-report/1" }));
  form.set("video_mp4", new Blob([bytes], { type: "video/mp4" }), "x.mp4");
  return new Request("https://x/api/runner/upload",
    { method: "POST", body: form, headers: { Authorization: "Bearer " + token } });
}

test("D1: job/token/upload persistenti, consume atomico monouso", async () => {
  const store = createD1Store(fakeD1());
  const { deps, job } = await setup(store);
  assert.equal((await store.listPendingJobs()).length, 1);
  const r = await handleRunner(uploadReq(job, job.upload_token), deps);
  assert.equal(r.status, 200);
  assert.equal((await r.json()).status, "qa_quarantine");
  assert.equal(deps.videoSink.puts.length, 1);
  const up = await store.getUpload(manifest.job_id);
  assert.equal(up.status, "qa_quarantine"); assert.ok(up.sink_key.endsWith(".mp4"));
  assert.equal((await store.getJob(manifest.job_id)).status, "qa_quarantine");
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), deps)).status, 401);
});

test("D1: token salvato solo come hash, cleanup scaduti", async () => {
  const db = fakeD1(); const store = createD1Store(db);
  const { job } = await setup(store);
  const rows = (await db.prepare("SELECT token_sha256 FROM runner_tokens").all()).results;
  assert.equal(rows.length, 1);
  assert.notEqual(rows[0].token_sha256, job.upload_token);
  assert.match(rows[0].token_sha256, /^[0-9a-f]{64}$/);
  assert.equal(await store.cleanupExpired(1000 + 16 * 60 * 1000), 1);
});

test("D1: hash errato 422 senza consumo, poi upload ok", async () => {
  const store = createD1Store(fakeD1());
  const { deps, job } = await setup(store);
  assert.equal((await handleRunner(uploadReq(job, job.upload_token, mp4(), "0".repeat(64)), deps)).status, 422);
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), deps)).status, 200);
});

test("KV fallback: stesso contratto, kind dichiarato", async () => {
  const store = createKVStore(fakeKV());
  const { deps, job } = await setup(store);
  assert.equal(store.kind, "kv");
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), deps)).status, 200);
  assert.equal((await store.getUpload(manifest.job_id)).status, "qa_quarantine");
});

test("fail-closed: niente store o niente sink = 501, token non consumato", async () => {
  const store = createMemoryStoreAsync();
  const { deps, job } = await setup(store, { videoSink: null });
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), deps)).status, 501);
  const ok = { ...deps, videoSink: sink() };
  assert.equal((await handleRunner(uploadReq(job, job.upload_token), ok)).status, 200);
  assert.equal((await handleRunner(new Request("https://x/api/runner/jobs"),
    { store: null, authDashboard: auth })).status, 501);
  assert.equal(storeFromEnv({}), null);
  assert.equal(storeFromEnv({ RUNNER_KV: fakeKV() }).kind, "kv");
  assert.equal(storeFromEnv({ RUNNER_DB: fakeD1(), RUNNER_KV: fakeKV() }).kind, "d1");
});

test("routing shell: api prima del fallback, /runner inietta fragment, asset, header", async () => {
  const store = createMemoryStoreAsync(); await addJob(store, manifest, 1000);
  const route = createRouter({
    store, authDashboard: auth, videoSink: sink(),
    shellHtml: "<html><!--RUNNER--></html>", runnerFragment: "<section id=runner></section>",
    assets: new Map([["/assets/runner.js", { body: "// runner", contentType: "text/javascript" }]]),
    fallback: async () => new Response("SPA"),
  });
  const api = await route(new Request("https://x/api/runner/jobs"));
  assert.equal(api.status, 200);
  assert.equal((await api.json()).jobs.length, 1);
  assert.equal(api.headers.get("cache-control"), "no-store");
  const page = await route(new Request("https://x/runner"));
  assert.ok((await page.text()).includes("id=runner"));
  assert.equal(page.headers.get("x-content-type-options"), "nosniff");
  const asset = await route(new Request("https://x/assets/runner.js"));
  assert.equal(await asset.text(), "// runner");
  assert.equal(await (await route(new Request("https://x/altro"))).text(), "SPA");
  assert.equal((await route(new Request("https://x/runner", { method: "POST" }))).status, 405);
});

test("routing: binding D1 da env, R2 sink da env", async () => {
  const route = createRouter({
    authDashboard: auth, shellHtml: "<!--RUNNER-->", runnerFragment: "",
    fallback: async () => new Response("SPA"),
  });
  const env = { RUNNER_DB: fakeD1(),
                RUNNER_R2: { async put() {} } };
  const store = createD1Store(env.RUNNER_DB);
  await addJob(store, manifest, 1000);
  const r = await route(new Request("https://x/api/runner/jobs"), env);
  assert.equal(r.status, 200);
  assert.equal((await r.json()).store, "d1");
});
