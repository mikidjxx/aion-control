// Optional Turso cache for non-authoritative, bounded read projections.
// D1 remains authoritative. Never replay mutations or financial/queue state to Turso.
export const PROJECTION_SCHEMA = "CREATE TABLE IF NOT EXISTS aion_read_cache (cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at INTEGER NOT NULL)";
const KEYS = new Set(["growth-v1", "shared-learning-v1"]);
const MAX_BYTES = 256 * 1024;
const WAIT = 4000;
function config(env) {
  if (env.AION_TURSO_ZERO_SPEND !== "confirmed") return null;
  try {
    const raw = String(env.TURSO_URL ?? "").trim().replace(/^libsql:\/\//i, "https://");
    const url = new URL(raw);
    if (url.protocol !== "https:" || !url.hostname.endsWith(".turso.io") ||
        url.username || url.password || url.port || url.search || url.hash ||
        (url.pathname !== "/" && url.pathname !== "")) return null;
    const token = String(env.TURSO_AUTH_TOKEN ?? "").trim();
    return token ? { endpoint: url.origin + "/v2/pipeline", token } : null;
  } catch { return null; }
}
const value = x => typeof x === "number"
  ? { type: "integer", value: String(x) } : { type: "text", value: String(x) };
const statement = (sql, args = [], want_rows = true) => ({
  type: "execute", stmt: { sql, args: args.map(value), want_rows }
});
async function execute(c, requests, fetcher) {
  const res = await fetcher(c.endpoint, {
    method: "POST", redirect: "error", signal: AbortSignal.timeout(WAIT),
    headers: { "Content-Type": "application/json", Authorization: "Bearer " + c.token },
    body: JSON.stringify({ requests: [...requests, { type: "close" }] })
  });
  if (!res.ok) throw new Error("turso_http_" + res.status);
  const json = await res.json();
  if (!Array.isArray(json.results) || json.results.length !== requests.length + 1)
    throw new Error("turso_bad_response");
  for (const result of json.results) {
    if (result.type !== "ok") {
      const error = new Error("turso_sql_error");
      error.missingTable = /no such table.*aion_read_cache/i.test(result.error?.message ?? "");
      throw error;
    }
  }
  return json.results.slice(0, -1).map(x => x.response?.result);
}
async function read(c, key, fetcher) {
  const [result] = await execute(c, [statement("SELECT payload,updated_at FROM aion_read_cache WHERE cache_key=?", [key])], fetcher);
  if (!result || !Array.isArray(result.rows)) throw new Error("turso_bad_rows");
  const row = result.rows[0];
  if (!row) return null;
  const raw = row[0]?.value;
  const updatedAt = Number(row[1]?.value);
  if (typeof raw !== "string" || new TextEncoder().encode(raw).length > MAX_BYTES || !Number.isSafeInteger(updatedAt))
    throw new Error("turso_bad_cache");
  return { value: JSON.parse(raw), updatedAt };
}
async function write(c, key, data, now, fetcher) {
  const payload = JSON.stringify(data);
  if (typeof payload !== "string" || new TextEncoder().encode(payload).length > MAX_BYTES) return false;
  await execute(c, [statement(PROJECTION_SCHEMA, [], false), statement(
    "INSERT INTO aion_read_cache(cache_key,payload,updated_at) VALUES(?,?,?) ON CONFLICT(cache_key) DO UPDATE SET payload=excluded.payload,updated_at=excluded.updated_at WHERE excluded.updated_at >= aion_read_cache.updated_at",
    [key, payload, now], false)], fetcher);
  return true;
}
// Fixed allowlist, bounded storage, no customer-supplied SQL. A stale copy may be used
// only if the caller explicitly permits it and the D1 read fails; no writes are retried.
export async function cachedProjection(env, key, loader, {ttlMs=300000, staleMs=0, now=Date.now(), fetcher=fetch}={}) {
  if (!KEYS.has(key)) throw new Error("projection_not_allowed");
  const c = config(env);
  if (!c) return { value: await loader(), source: "d1", stale: false };
  let saved=null, canWrite=true;
  try { saved=await read(c,key,fetcher); }
  catch(e) { canWrite=!!e.missingTable; }
  const age=saved ? now-saved.updatedAt : Infinity;
  if (saved && age>=0 && age<ttlMs) return {value:saved.value,source:"turso",stale:false};
  let data;
  try { data=await loader(); }
  catch(e) {
    if (saved && age>=0 && age<=staleMs) return {value:saved.value,source:"turso",stale:true};
    throw e;
  }
  if (canWrite) try { await write(c,key,data,now,fetcher); } catch { /* D1 data is still valid. */ }
  return {value:data,source:"d1",stale:false};
}
export async function secondaryStatus(env, fetcher=fetch) {
  const c = config(env);
  if (!c) return {provider:"turso",status:"not_configured",role:"read_projection_cache",authoritative:false};
  try {
    const [result]=await execute(c,[statement("SELECT 1")],fetcher);
    if (Number(result?.rows?.[0]?.[0]?.value)!==1) throw new Error("probe_failed");
    return {provider:"turso",status:"reachable",role:"read_projection_cache",authoritative:false};
  } catch { return {provider:"turso",status:"unreachable",role:"read_projection_cache",authoritative:false}; }
}
