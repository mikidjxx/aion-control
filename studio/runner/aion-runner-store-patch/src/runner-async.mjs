// AION #runner — handler async su store persistente (D1/KV).
// Stesso contratto della patch precedente, ma: store async, consume token
// atomico su D1, video byte solo verso videoSink privato (mai D1/KV),
// fail-closed 501 se sink o store non configurati (token NON consumato).

const enc = new TextEncoder();
export async function sha256Hex(data) {
  const buf = typeof data === "string" ? enc.encode(data) : data;
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, "0")).join("");
}
function randomToken() {
  const b = new Uint8Array(32); crypto.getRandomValues(b);
  return [...b].map(x => x.toString(16).padStart(2, "0")).join("");
}
const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json" } });

export async function addJob(store, manifest, now = Date.now()) {
  const job = { id: manifest.job_id, manifest,
                manifest_sha256: await sha256Hex(JSON.stringify(manifest)), status: "pending" };
  await store.putJob(job, now); return job;
}
export async function issueToken(store, job, ttlMs = 15 * 60 * 1000, now = Date.now()) {
  const token = randomToken();
  await store.putToken(await sha256Hex(token), {
    job_id: job.id, manifest_sha256: job.manifest_sha256,
    expires_at: now + Math.min(ttlMs, 15 * 60 * 1000),
  });
  return token;
}

export async function handleRunner(request, { store, authDashboard, videoSink,
                                               maxBytes = 200 * 1024 * 1024, now = Date.now() }) {
  if (!store) return json({ error: "store_not_configured" }, 501);
  const url = new URL(request.url), path = url.pathname;

  if (request.method === "GET" && path === "/api/runner/jobs") {
    if (!await authDashboard(request)) return json({ error: "unauthorized" }, 401);
    return json({ jobs: await store.listPendingJobs(), store: store.kind });
  }
  const m = path.match(/^\/api\/runner\/jobs\/([\w-]+)$/);
  if (request.method === "GET" && m) {
    if (!await authDashboard(request)) return json({ error: "unauthorized" }, 401);
    const job = await store.getJob(m[1]);
    if (!job) return json({ error: "job_not_found" }, 404);
    if (job.status !== "pending") return json({ error: "job_completed" }, 409);
    const upload_token = await issueToken(store, job, undefined, now);
    return json({ manifest: job.manifest, manifest_sha256: job.manifest_sha256,
                  upload_token, token_ttl_s: 900 });
  }
  if (request.method === "POST" && path === "/api/runner/upload") {
    if (!videoSink) return json({ error: "video_sink_not_configured" }, 501);
    const bearer = (request.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
    if (!bearer) return json({ error: "token_missing" }, 401);
    const tokenHash = await sha256Hex(bearer);
    const rec = await store.getToken(tokenHash);
    if (!rec || rec.used || rec.expires_at < now)
      return json({ error: "token_invalid_or_expired" }, 401);
    const form = await request.formData();
    const job = await store.getJob(String(form.get("job_id") || ""));
    if (!job || job.id !== rec.job_id) return json({ error: "job_mismatch" }, 422);
    if (job.status !== "pending") return json({ error: "job_completed" }, 409);
    if (String(form.get("manifest_sha256") || "") !== rec.manifest_sha256)
      return json({ error: "manifest_hash_mismatch" }, 422);
    const video = form.get("video_mp4");
    if (!video || typeof video.arrayBuffer !== "function")
      return json({ error: "video_missing" }, 422);
    if (video.size > maxBytes) return json({ error: "too_large" }, 413);
    if (video.type && !["video/mp4", "application/octet-stream"].includes(video.type))
      return json({ error: "bad_content_type" }, 422);
    const bytes = new Uint8Array(await video.arrayBuffer());
    if (bytes.length < 12 || String.fromCharCode(...bytes.slice(4, 8)) !== "ftyp")
      return json({ error: "not_mp4" }, 422);
    let report = null;
    try { report = JSON.parse(String(form.get("report_json") || "null")); }
    catch { return json({ error: "bad_report" }, 422); }
    // Consume atomico PRIMA di scrivere: upload concorrente perde con 401.
    if (!await store.consumeToken(tokenHash, now))
      return json({ error: "token_invalid_or_expired" }, 401);
    const sha256 = await sha256Hex(bytes);
    const sink_key = await videoSink.put(job.id, bytes, sha256);
    await store.putUpload({ job_id: job.id, sha256, bytes: bytes.length,
                            report, sink_key, status: "qa_quarantine" }, now);
    await store.setJobStatus(job.id, "qa_quarantine", now);
    return json({ accepted: true, status: "qa_quarantine", sha256 }, 200);
  }
  return json({ error: "not_found" }, 404);
}
