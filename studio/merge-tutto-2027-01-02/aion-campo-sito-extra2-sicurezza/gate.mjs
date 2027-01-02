import { isSafeImportUrl, isPrivateHost, contentLengthOk, readBodyCapped, makeRateLimiter, timingSafeEqualStr, redactUrlForLog, apiSecurityHeaders } from "./security-extra.mjs";
import { writeFileSync } from "node:fs";

const checks = [];
const t = (name, cond) => checks.push({ name, pass: !!cond });

t("https pubblico ok", isSafeImportUrl("https://example.com/video.mp4").ok);
t("http bloccato", !isSafeImportUrl("http://example.com/v.mp4").ok);
t("localhost bloccato", !isSafeImportUrl("https://localhost/v.mp4").ok);
t("metadata 169.254 bloccato", !isSafeImportUrl("https://169.254.169.254/latest/meta-data").ok);
t("10.x bloccato", isPrivateHost("10.0.0.5"));
t("192.168 bloccato", isPrivateHost("192.168.1.1"));
t("credenziali url bloccate", !isSafeImportUrl("https://user:pass@example.com/v.mp4").ok);
t("content-length oltre cap", !contentLengthOk({ "content-length": "200000000" }, 100_000_000).ok);
t("content-length mancante fail-closed", !contentLengthOk({}, 1000).ok);

let capped = false;
try { await readBodyCapped(new Response(new Uint8Array(5000)), 1000); } catch { capped = true; }
t("body a chunk oltre cap interrotto", capped);
const body = await readBodyCapped(new Response(new Uint8Array(500)), 1000);
t("body sotto cap letto", body.byteLength === 500);

const allow = makeRateLimiter({ capacity: 3, refillPerSec: 1 });
const seq = [allow("ip1", 0).ok, allow("ip1", 0).ok, allow("ip1", 0).ok, allow("ip1", 0).ok];
t("rate limit blocca 4a richiesta", seq.join() === "true,true,true,false");
t("rate limit refill dopo 1s", allow("ip1", 1000).ok);
t("rate limit chiave separata", allow("ip2", 0).ok);

t("token uguale constant-time", await timingSafeEqualStr("abc123", "abc123"));
t("token diverso constant-time", !(await timingSafeEqualStr("abc123", "abc124")));
t("token lunghezza diversa", !(await timingSafeEqualStr("a", "abcdefgh")));

t("log redige query firmata", redactUrlForLog("https://x.dev/v.mp4?sig=SEGRETO&version=1") === "https://x.dev/v.mp4?[redacted]");
const h = apiSecurityHeaders();
t("CSP API senza unsafe-inline", !h["Content-Security-Policy"].includes("unsafe-inline"));
t("nosniff presente", h["X-Content-Type-Options"] === "nosniff");

const passed = checks.filter((c) => c.pass).length;
const gate = { agent: "CampoSitoExtra2", date: "2027-01-02", gate: passed === checks.length ? "PASS" : "FAIL",
  passed, total: checks.length, checks, zero_spend: true, merge: false,
  blockers_coperti: ["rate limit auth/API (best-effort isolate)", "SSRF import URL + cap body", "redazione query log", "confronto token constant-time", "header sicurezza API"],
  gap_onesto: ["rate limit in memoria isolate non è limite duro globale: serve Cloudflare Rate Limiting/Durable Object",
    "host da ri-validare dopo ogni redirect lato Worker (DNS rebinding residuo)",
    "CSP pagina HTML con unsafe-inline resta finché script inline non migra a nonce/hash",
    "modulo staging non ancora integrato nel Worker: serve merge raggruppato approvato Mirko"] };
writeFileSync(new URL("./gate.json", import.meta.url), JSON.stringify(gate, null, 2));
console.log(`${gate.gate} ${passed}/${checks.length}`);
for (const c of checks) console.log(c.pass ? "OK " : "FAIL", c.name);
process.exit(passed === checks.length ? 0 : 2);
