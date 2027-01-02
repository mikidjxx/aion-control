import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { createD1Store } from "../src/runner-store.mjs";
import { handleRunner, sha256Hex } from "../src/runner-async.mjs";

const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const manifest = JSON.parse(read("../seed/manifest-shot2.json"));
const expectedHash = read("../seed/manifest-shot2.sha256").split(/\s+/)[0];

function fakeD1WithSeed() {
  const db = new DatabaseSync(":memory:");
  db.exec(read("../seed/0001_runner_store.sql"));
  db.exec(read("../seed/0002_seed_job_shot2.sql"));
  const wrap = {
    raw: db,
    prepare(sql) {
      let binds = [];
      const stmt = {
        bind(...b) { binds = b; return stmt; },
        async run() {
          const r = db.prepare(sql).run(...binds);
          return { meta: { changes: Number(r.changes) } };
        },
        async first() { return db.prepare(sql).get(...binds) ?? null; },
        async all() { return { results: db.prepare(sql).all(...binds) }; },
      };
      return stmt;
    },
  };
  return wrap;
}

const mp4 = () => {
  const b = new Uint8Array(64);
  b.set([0, 0, 0, 24], 0);
  b.set([..."ftyp"].map((c) => c.charCodeAt(0)), 4);
  return b;
};

test("seed shot2: hash manifest coerente col codice runner", async () => {
  assert.equal(manifest.job_id, "arena-shot2-benchmark-v1");
  assert.equal(await sha256Hex(JSON.stringify(manifest)), expectedHash);
  assert.equal(manifest.formato.larghezza, 720);
  assert.equal(manifest.formato.altezza, 1280);
  assert.equal(manifest.soggetti.find((s) => s.id === "megalodonte").conteggio, 1);
});

test("seed shot2: D1 una riga pending, idempotente, nessun token seed", async () => {
  const db = fakeD1WithSeed();
  db.raw.exec(read("../seed/0002_seed_job_shot2.sql")); // riesecuzione: no duplicati/reset
  const rows = db.raw.prepare(
    "SELECT id,status,manifest_sha256 FROM runner_jobs WHERE id=?",
  ).all(manifest.job_id);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].status, "pending");
  assert.equal(rows[0].manifest_sha256, expectedHash);
  const tokens = db.raw.prepare(
    "SELECT COUNT(*) AS n FROM runner_tokens WHERE job_id=?",
  ).get(manifest.job_id);
  assert.equal(Number(tokens.n), 0);
  const store = createD1Store(db);
  assert.deepEqual((await store.listPendingJobs()).map((j) => j.id), [manifest.job_id]);
  assert.deepEqual((await store.getJob(manifest.job_id)).manifest, manifest);
});

test("seed shot2: upload va in R2 fake quarantena, token monouso", async () => {
  const db = fakeD1WithSeed();
  const store = createD1Store(db);
  const puts = [];
  const deps = {
    store,
    authDashboard: async () => true,
    videoSink: {
      async put(jobId, bytes, sha) {
        const key = `runner-quarantine/${jobId}/${sha}.mp4`;
        puts.push({ key, n: bytes.length });
        return key;
      },
    },
    now: Date.now(),
  };
  const jobRes = await handleRunner(
    new Request(`https://x/api/runner/jobs/${manifest.job_id}`), deps);
  assert.equal(jobRes.status, 200);
  const job = await jobRes.json();
  assert.equal(job.manifest_sha256, expectedHash);
  assert.equal(job.token_ttl_s, 900);

  const upload = () => {
    const form = new FormData();
    form.set("job_id", manifest.job_id);
    form.set("manifest_sha256", job.manifest_sha256);
    form.set("report_json", JSON.stringify({ schema: "aion-runner-report/1" }));
    form.set("video_mp4", new Blob([mp4()], { type: "video/mp4" }), "shot2.mp4");
    return new Request("https://x/api/runner/upload", {
      method: "POST", body: form,
      headers: { Authorization: "Bearer " + job.upload_token },
    });
  };
  const ok = await handleRunner(upload(), deps);
  assert.equal(ok.status, 200);
  assert.equal((await ok.json()).status, "qa_quarantine");
  assert.equal(puts.length, 1);
  assert.ok(puts[0].key.startsWith("runner-quarantine/arena-shot2-benchmark-v1/"));
  assert.equal((await store.getUpload(manifest.job_id)).status, "qa_quarantine");
  assert.equal((await store.getJob(manifest.job_id)).status, "qa_quarantine");
  assert.equal((await handleRunner(upload(), deps)).status, 401);
});

test("checklist: login rinviati, zero spend, stop carta, rollback", () => {
  const md = read("../CHECKLIST-MIRKO-IT.md");
  for (const needle of [
    "NON fare login", "Zero spend", "aion-runner", "aion-runner-quarantine",
    "RUNNER_DB", "RUNNER_R2", "arena-shot2-benchmark-v1", expectedHash,
    "qa_quarantine", "Rollback sicuro", "Login Comfy",
  ]) assert.ok(md.includes(needle), `manca: ${needle}`);
});
