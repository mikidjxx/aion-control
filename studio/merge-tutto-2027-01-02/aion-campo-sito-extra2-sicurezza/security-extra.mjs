// AION CampoSitoExtra2 — fix sicurezza extra, modulo originale zero-dipendenze.
// Da integrare nel Worker aion-control nel merge raggruppato approvato da Mirko.
// Copre i blocker Revisione Sito4: rate limit, SSRF import URL, log query,
// confronto token constant-time, header sicurezza API, cap body.

const PRIVATE_HOST = /^(localhost|.*\.local|.*\.internal)$/i;

function ipv4Parts(host) {
  const m = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (!m) return null;
  const p = m.slice(1).map(Number);
  return p.every((n) => n >= 0 && n <= 255) ? p : null;
}

export function isPrivateHost(hostname) {
  const host = String(hostname || "").toLowerCase().replace(/^\[|\]$/g, "");
  if (!host || PRIVATE_HOST.test(host)) return true;
  if (host === "::1" || host.startsWith("fe80:") || host.startsWith("fc") || host.startsWith("fd")) return true;
  const p = ipv4Parts(host);
  if (!p) return false;
  const [a, b] = p;
  return a === 10 || a === 127 || a === 0 ||
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    (a === 169 && b === 254) || // link-local / metadata cloud
    (a === 100 && b >= 64 && b <= 127);
}

// Import URL: solo https pubblico, niente credenziali in URL, niente host privati.
// Nota onesta: resta da ri-validare l'host dopo ogni redirect lato Worker.
export function isSafeImportUrl(raw) {
  let u;
  try { u = new URL(String(raw)); } catch { return { ok: false, reason: "url_non_valido" }; }
  if (u.protocol !== "https:") return { ok: false, reason: "solo_https" };
  if (u.username || u.password) return { ok: false, reason: "credenziali_in_url" };
  if (isPrivateHost(u.hostname)) return { ok: false, reason: "host_privato" };
  return { ok: true, url: u.toString() };
}

// Cap dimensione prima di arrayBuffer: Content-Length dichiarato + lettura a chunk con tetto.
export function contentLengthOk(headers, maxBytes) {
  const v = Number(headers?.get?.("content-length") ?? headers?.["content-length"]);
  if (!Number.isFinite(v)) return { ok: false, reason: "content_length_mancante" };
  return v <= maxBytes ? { ok: true, bytes: v } : { ok: false, reason: "troppo_grande", bytes: v };
}

export async function readBodyCapped(response, maxBytes) {
  const reader = response.body.getReader();
  const chunks = []; let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > maxBytes) { await reader.cancel(); throw new Error("body_oltre_cap"); }
    chunks.push(value);
  }
  const out = new Uint8Array(total); let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.byteLength; }
  return out;
}

// Rate limit token-bucket in memoria isolate (best-effort) + chiave per IP/route.
// Per limite duro usare Cloudflare Rate Limiting / Durable Object: dichiarato nel report.
export function makeRateLimiter({ capacity = 60, refillPerSec = 1 } = {}) {
  const buckets = new Map();
  return function allow(key, nowMs = Date.now()) {
    const b = buckets.get(key) ?? { tokens: capacity, last: nowMs };
    b.tokens = Math.min(capacity, b.tokens + ((nowMs - b.last) / 1000) * refillPerSec);
    b.last = nowMs;
    const ok = b.tokens >= 1;
    if (ok) b.tokens -= 1;
    buckets.set(key, b);
    return { ok, remaining: Math.floor(b.tokens), retryAfterSec: ok ? 0 : Math.ceil((1 - b.tokens) / refillPerSec) };
  };
}

// Confronto constant-time su stringhe (hash prima per lunghezze diverse).
export async function timingSafeEqualStr(a, b) {
  const enc = new TextEncoder();
  const [ha, hb] = await Promise.all([a, b].map(async (s) =>
    new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(String(s))))));
  let diff = 0;
  for (let i = 0; i < ha.length; i++) diff |= ha[i] ^ hb[i];
  return diff === 0;
}

// Redazione query per log: mai URL firmati/version/token nei log.
export function redactUrlForLog(raw) {
  try {
    const u = new URL(String(raw));
    return `${u.origin}${u.pathname}${u.search ? "?[redacted]" : ""}`;
  } catch { return "[url-non-valido]"; }
}

// Header sicurezza per risposte API (la pagina HTML inline resta da migrare a nonce/hash).
export function apiSecurityHeaders() {
  return {
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Cross-Origin-Resource-Policy": "same-origin",
  };
}
