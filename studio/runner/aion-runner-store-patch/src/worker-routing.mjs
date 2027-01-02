// AION shell routing — patch pronta merge: /api/runner/* prima del fallback
// SPA, pagina /runner (alias server di #runner), asset runner serviti dal
// sito (niente CDN), header sicurezza, token mai in URL.
import { handleRunner } from "./runner-async.mjs";
import { storeFromEnv } from "./runner-store.mjs";

const SECURITY = {
  "x-content-type-options": "nosniff",
  "referrer-policy": "no-referrer",
  "cache-control": "no-store",
};
const withSec = (res) => {
  const h = new Headers(res.headers);
  for (const [k, v] of Object.entries(SECURITY)) h.set(k, v);
  return new Response(res.body, { status: res.status, headers: h });
};

// deps: { authDashboard(request)->bool, shellHtml, runnerFragment,
//         assets: Map<path,{body,contentType}>, videoSink, fallback(request) }
// env: binding Worker (RUNNER_DB D1 preferito, RUNNER_KV fallback, RUNNER_R2 sink)
export function createRouter(deps) {
  return async function route(request, env = {}) {
    const url = new URL(request.url), path = url.pathname;

    if (path.startsWith("/api/runner/")) {
      const store = deps.store || storeFromEnv(env);
      const videoSink = deps.videoSink || (env.RUNNER_R2 ? {
        async put(jobId, bytes, sha256) {
          const key = `runner-quarantine/${jobId}/${sha256}.mp4`;
          await env.RUNNER_R2.put(key, bytes, { httpMetadata: { contentType: "video/mp4" } });
          return key;
        },
      } : null);
      return withSec(await handleRunner(request,
        { store, authDashboard: deps.authDashboard, videoSink }));
    }

    if (path === "/runner" || path === "/runner/") {
      if (request.method !== "GET") return withSec(new Response("method_not_allowed", { status: 405 }));
      // La shell esistente resta una: inietta il fragment #runner al marker.
      const html = deps.shellHtml.includes("<!--RUNNER-->")
        ? deps.shellHtml.replace("<!--RUNNER-->", deps.runnerFragment)
        : deps.shellHtml + deps.runnerFragment;
      return withSec(new Response(html, { headers: { "content-type": "text/html; charset=utf-8" } }));
    }

    const asset = deps.assets?.get(path);
    if (asset && request.method === "GET") {
      return withSec(new Response(asset.body,
        { headers: { "content-type": asset.contentType, "cache-control": "public, max-age=3600" } }));
    }

    return deps.fallback(request); // shell SPA esistente, invariata
  };
}
