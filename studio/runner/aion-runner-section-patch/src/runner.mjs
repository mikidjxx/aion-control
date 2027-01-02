// AION #runner — endpoint jobs/upload con token monouso (pacchetto patch, zero spend).
// Integrazione: nel Worker principale, instrada /api/runner/* a handleRunner()
// passando authDashboard (login esistente) e uno store persistente (D1/KV) con la
// stessa interfaccia di createMemoryStore(). Nessun segreto nel manifest, token
// solo in header Authorization, mai in URL, scadenza <=15 min, legato a job+hash.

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

export function createMemoryStore() {
  return { jobs: new Map(), tokens: new Map(), uploads: new Map() };
}
export async function addJob(store, manifest) {
  const manifest_sha256 = await sha256Hex(JSON.stringify(manifest));
  const job = { id: manifest.job_id, manifest, manifest_sha256, status: "pending" };
  store.jobs.set(job.id, job); return job;
}
export async function issueToken(store, job, ttlMs = 15 * 60 * 1000, now = Date.now()) {
  const token = randomToken();
  store.tokens.set(await sha256Hex(token), {
    job_id: job.id, manifest_sha256: job.manifest_sha256,
    expires_at: now + Math.min(ttlMs, 15 * 60 * 1000), used: false,
  });
  return token; // mostrato una sola volta alla pagina #runner autenticata
}

export async function handleRunner(request, { store, authDashboard, maxBytes = 200 * 1024 * 1024, now = Date.now() }) {
  const url = new URL(request.url);
  const path = url.pathname;

  if (request.method === "GET" && path === "/api/runner/jobs") {
    if (!await authDashboard(request)) return json({ error: "unauthorized" }, 401);
    return json({ jobs: [...store.jobs.values()].filter(j => j.status === "pending")
      .map(j => ({ id: j.id, manifest_sha256: j.manifest_sha256, status: j.status })) });
  }
  const m = path.match(/^\/api\/runner\/jobs\/([\w-]+)$/);
  if (request.method === "GET" && m) {
    if (!await authDashboard(request)) return json({ error: "unauthorized" }, 401);
    const job = store.jobs.get(m[1]);
    if (!job) return json({ error: "job_not_found" }, 404);
    if (job.status !== "pending") return json({ error: "job_completed" }, 409);
    const upload_token = await issueToken(store, job, undefined, now);
    return json({ manifest: job.manifest, manifest_sha256: job.manifest_sha256, upload_token, token_ttl_s: 900 });
  }
  if (request.method === "POST" && path === "/api/runner/upload") {
    const bearer = (request.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
    if (!bearer) return json({ error: "token_missing" }, 401);
    const rec = store.tokens.get(await sha256Hex(bearer));
    if (!rec || rec.used || rec.expires_at < now) return json({ error: "token_invalid_or_expired" }, 401);
    const form = await request.formData();
    const job = store.jobs.get(String(form.get("job_id") || ""));
    if (!job || job.id !== rec.job_id) return json({ error: "job_mismatch" }, 422);
    if (job.status !== "pending") return json({ error: "job_completed" }, 409);
    if (String(form.get("manifest_sha256") || "") !== rec.manifest_sha256)
      return json({ error: "manifest_hash_mismatch" }, 422);
    const video = form.get("video_mp4");
    if (!video || typeof video.arrayBuffer !== "function") return json({ error: "video_missing" }, 422);
    if (video.size > maxBytes) return json({ error: "too_large" }, 413);
    if (video.type && !["video/mp4", "application/octet-stream"].includes(video.type))
      return json({ error: "bad_content_type" }, 422);
    const bytes = new Uint8Array(await video.arrayBuffer());
    // ftyp box check: niente file rinominati in quarantena
    if (bytes.length < 12 || String.fromCharCode(...bytes.slice(4, 8)) !== "ftyp")
      return json({ error: "not_mp4" }, 422);
    let report = null;
    try { report = JSON.parse(String(form.get("report_json") || "null")); } catch { return json({ error: "bad_report" }, 422); }
    rec.used = true; // monouso: consumato solo a upload accettato
    job.status = "qa_quarantine"; // promosso solo dopo gate QA hero
    const upload = { job_id: job.id, sha256: await sha256Hex(bytes), bytes: bytes.length, report, status: "qa_quarantine" };
    store.uploads.set(job.id, upload);
    return json({ accepted: true, status: upload.status, sha256: upload.sha256 }, 200);
  }
  return json({ error: "not_found" }, 404);
}
