// AION runner — store persistente D1 (primario) / KV (fallback dichiarato).
// Interfaccia async unica: putJob/getJob/listPendingJobs/setJobStatus,
// putToken/getToken/consumeToken, putUpload/getUpload, cleanupExpired.
// D1: consumeToken è ATOMICO (UPDATE condizionale) → token davvero monouso
// anche con upload concorrenti. KV: eventually consistent, consume NON atomico:
// usarlo solo se D1 non disponibile, accettando una finestra di doppio uso;
// per questo la spec raccomanda D1 e KV solo come cache manifest/lettura.

export function createD1Store(db) {
  const q = (sql, ...binds) => db.prepare(sql).bind(...binds);
  return {
    kind: "d1",
    async putJob(job, now = Date.now()) {
      await q(`INSERT INTO runner_jobs(id,manifest_json,manifest_sha256,status,created_at,updated_at)
               VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
               manifest_json=excluded.manifest_json, manifest_sha256=excluded.manifest_sha256,
               updated_at=excluded.updated_at`,
        job.id, JSON.stringify(job.manifest), job.manifest_sha256, job.status || "pending", now, now).run();
      return job;
    },
    async getJob(id) {
      const r = await q("SELECT * FROM runner_jobs WHERE id=?", id).first();
      return r ? { id: r.id, manifest: JSON.parse(r.manifest_json),
                   manifest_sha256: r.manifest_sha256, status: r.status } : null;
    },
    async listPendingJobs(limit = 50) {
      const { results } = await q(
        "SELECT id,manifest_sha256,status FROM runner_jobs WHERE status='pending' ORDER BY created_at LIMIT ?",
        limit).all();
      return results;
    },
    async setJobStatus(id, status, now = Date.now()) {
      const r = await q("UPDATE runner_jobs SET status=?,updated_at=? WHERE id=?", status, now, id).run();
      return (r.meta?.changes ?? r.changes ?? 0) > 0;
    },
    async putToken(tokenSha256, rec) {
      await q("INSERT INTO runner_tokens(token_sha256,job_id,manifest_sha256,expires_at,used_at) VALUES(?,?,?,?,NULL)",
        tokenSha256, rec.job_id, rec.manifest_sha256, rec.expires_at).run();
    },
    async getToken(tokenSha256) {
      const r = await q("SELECT * FROM runner_tokens WHERE token_sha256=?", tokenSha256).first();
      return r ? { job_id: r.job_id, manifest_sha256: r.manifest_sha256,
                   expires_at: r.expires_at, used: r.used_at != null } : null;
    },
    // Atomico: riesce una sola volta, solo se non usato e non scaduto.
    async consumeToken(tokenSha256, now = Date.now()) {
      const r = await q(`UPDATE runner_tokens SET used_at=?
                         WHERE token_sha256=? AND used_at IS NULL AND expires_at>=?`,
        now, tokenSha256, now).run();
      return (r.meta?.changes ?? r.changes ?? 0) === 1;
    },
    async putUpload(upload, now = Date.now()) {
      await q(`INSERT INTO runner_uploads(job_id,sha256,bytes,report_json,sink_key,status,created_at)
               VALUES(?,?,?,?,?,?,?) ON CONFLICT(job_id) DO NOTHING`,
        upload.job_id, upload.sha256, upload.bytes,
        upload.report ? JSON.stringify(upload.report) : null,
        upload.sink_key || null, upload.status || "qa_quarantine", now).run();
    },
    async getUpload(jobId) {
      const r = await q("SELECT * FROM runner_uploads WHERE job_id=?", jobId).first();
      return r ? { job_id: r.job_id, sha256: r.sha256, bytes: r.bytes,
                   report: r.report_json ? JSON.parse(r.report_json) : null,
                   sink_key: r.sink_key, status: r.status } : null;
    },
    async cleanupExpired(now = Date.now()) {
      const r = await q("DELETE FROM runner_tokens WHERE expires_at<? AND used_at IS NULL", now).run();
      return r.meta?.changes ?? r.changes ?? 0;
    },
  };
}

export function createKVStore(kv) {
  // Chiavi: job:<id>, token:<sha256>, upload:<job_id>. TTL token = scadenza.
  const get = async k => { const v = await kv.get(k); return v ? JSON.parse(v) : null; };
  const put = (k, v, opts) => kv.put(k, JSON.stringify(v), opts);
  return {
    kind: "kv",
    async putJob(job) { await put("job:" + job.id, job); return job; },
    async getJob(id) { return get("job:" + id); },
    async listPendingJobs() {
      const { keys } = await kv.list({ prefix: "job:" });
      const jobs = await Promise.all(keys.map(k => get(k.name)));
      return jobs.filter(j => j && j.status === "pending")
        .map(j => ({ id: j.id, manifest_sha256: j.manifest_sha256, status: j.status }));
    },
    async setJobStatus(id, status) {
      const job = await get("job:" + id); if (!job) return false;
      job.status = status; await put("job:" + id, job); return true;
    },
    async putToken(tokenSha256, rec) {
      const ttl = Math.max(60, Math.ceil((rec.expires_at - Date.now()) / 1000));
      await put("token:" + tokenSha256, { ...rec, used: false }, { expirationTtl: ttl });
    },
    async getToken(tokenSha256) { return get("token:" + tokenSha256); },
    // NON atomico (KV eventually consistent): finestra di doppio uso possibile.
    async consumeToken(tokenSha256, now = Date.now()) {
      const rec = await get("token:" + tokenSha256);
      if (!rec || rec.used || rec.expires_at < now) return false;
      rec.used = true; await put("token:" + tokenSha256, rec);
      return true;
    },
    async putUpload(upload) { await put("upload:" + upload.job_id, upload); },
    async getUpload(jobId) { return get("upload:" + jobId); },
    async cleanupExpired() { return 0; }, // TTL KV scade da solo
  };
}

export function createMemoryStoreAsync() {
  const jobs = new Map(), tokens = new Map(), uploads = new Map();
  return {
    kind: "memory",
    async putJob(job) { jobs.set(job.id, structuredClone(job)); return job; },
    async getJob(id) { const j = jobs.get(id); return j ? structuredClone(j) : null; },
    async listPendingJobs() {
      return [...jobs.values()].filter(j => j.status === "pending")
        .map(j => ({ id: j.id, manifest_sha256: j.manifest_sha256, status: j.status }));
    },
    async setJobStatus(id, status) { const j = jobs.get(id); if (!j) return false; j.status = status; return true; },
    async putToken(h, rec) { tokens.set(h, { ...rec, used: false }); },
    async getToken(h) { const t = tokens.get(h); return t ? { ...t } : null; },
    async consumeToken(h, now = Date.now()) {
      const t = tokens.get(h);
      if (!t || t.used || t.expires_at < now) return false;
      t.used = true; return true;
    },
    async putUpload(u) { if (!uploads.has(u.job_id)) uploads.set(u.job_id, structuredClone(u)); },
    async getUpload(id) { const u = uploads.get(id); return u ? structuredClone(u) : null; },
    async cleanupExpired(now = Date.now()) {
      let n = 0; for (const [h, t] of tokens) if (!t.used && t.expires_at < now) { tokens.delete(h); n++; }
      return n;
    },
  };
}

// Sceglie lo store dai binding Worker: D1 preferito, KV fallback, altrimenti null
// (fail-closed: niente store in memoria in produzione, si perderebbe al restart).
export function storeFromEnv(env) {
  if (env?.RUNNER_DB) return createD1Store(env.RUNNER_DB);
  if (env?.RUNNER_KV) return createKVStore(env.RUNNER_KV);
  return null;
}
