// AION site honesty core: pure, dependency-free fixes for the remaining
// site defects found by audit (main 3bda315, PR #465).
//
// Defects addressed here, each verified by reading the live code:
// 1. Stats shape mismatch: backend channels carry `service`, the page looked
//    up `c.id`, and per-video views live in `post.metrics.views`, not
//    `post.views` — so cards/performance silently showed placeholders.
// 2. Hardcoded snapshot (TikTok 17 likes / YouTube 1 Short, 1 Jan) presented
//    next to live cards with no staleness label.
// 3. Dead UI: topbar bell/help buttons had no data-do handler at all.
// 4. Publish controls promised automatic queueing ("Metti in coda sui
//    canali", Buffer wording) while upload is always manual by Mirko, and
//    "caricato a mano" was localStorage-only and toggleable by accident,
//    risking double publication.
// 5. Unauthenticated /api/* requests reached the metered() D1 wrapper
//    (usage write per request) before handler-level auth rejected them;
//    only a subset of routes was gated before touching the database.

export const MANUAL_WORDING = Object.freeze({
  mode: "Upload manuale tuo",
  ready: "Pacchetto pronto da caricare a mano",
  done: "Caricato a mano da te",
  hint: "AION prepara titolo, caption, hashtag e checklist. Carichi sempre tu: nessuna pubblicazione automatica.",
});

const numOrNull = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);

// --- 1+2. Statistics: one honest shape -------------------------------------
// Accepts the real backend snapshot ({channels:[{service,posts:[{metrics}],
// daily,read_at,ready,...}]}) and returns page-ready cards. Missing numbers
// stay null (rendered as —), never invented and never backfilled from a
// hardcoded snapshot unless that snapshot is dated and labelled stale.
export function normalizeStats(chan, { rangeDays = 7, known = {} } = {}) {
  const channels = Array.isArray(chan?.channels) ? chan.channels : [];
  const cards = ["youtube", "tiktok", "instagram"].map((id) => {
    const c = channels.find((x) => (x.service ?? x.id) === id) ?? null;
    const posts = Array.isArray(c?.posts) ? c.posts : [];
    const total = (key) => {
      const vals = posts.map((p) => numOrNull(p?.metrics?.[key])).filter((v) => v !== null);
      return vals.length ? vals.reduce((a, b) => a + b, 0) : null;
    };
    const snap = known[id] ?? null;
    const live = {
      views: total("views"),
      likes: total("reactions") ?? total("likes"),
      videos: c?.read_at || posts.length ? posts.length : null,
    };
    return {
      id,
      connected: !!c?.ready,
      readAt: c?.read_at ?? null,
      readError: c?.read_error ?? null,
      views: live.views,
      likes: live.likes,
      videos: live.videos,
      // A dated snapshot is shown only as a labelled fallback, never as live.
      snapshot:
        snap && (live.views === null || live.likes === null || live.videos === null)
          ? { ...snap, stale: true, label: `Snapshot pubblico ${snap.date ?? "datato"} · non è il dato live` }
          : null,
      daily: (Array.isArray(c?.daily) ? c.daily : [])
        .filter((d) => d && typeof d.day === "string")
        .slice(-Math.max(1, rangeDays))
        .map((d) => ({ day: d.day, posts: numOrNull(d.posts), views: numOrNull(d.views) })),
    };
  });
  const performance = channels
    .flatMap((c) =>
      (Array.isArray(c?.posts) ? c.posts : []).map((p) => ({
        channel: c.service ?? c.id ?? null,
        title: p?.title ?? "Video",
        url: p?.url ?? null,
        views: numOrNull(p?.metrics?.views),
        likes: numOrNull(p?.metrics?.reactions) ?? numOrNull(p?.metrics?.likes),
      })),
    )
    .filter((p) => p.views !== null)
    .sort((a, b) => b.views - a.views)
    .slice(0, 3);
  return { cards, performance, rangeDays };
}

// --- 3. Dead UI registry ----------------------------------------------------
// Every topbar/control button must declare an action the click router knows.
// Bell and help were rendered with no data-do: clicks did nothing.
export const UI_ACTIONS = Object.freeze({
  notifications: { label: "Notifiche", target: "#publish", hint: "Video pronti e pacchetti da caricare a mano" },
  help: { label: "Aiuto", target: "#panel", hint: "Guida in quattro passi: crea, importa, pubblica, libreria" },
  reload: { label: "Aggiorna", target: null, hint: "Rilegge i dati veri dal sito" },
  menu: { label: "Menu", target: null, hint: "Apri o chiudi il menu" },
  logout: { label: "Esci", target: null, hint: "Chiude la sessione su questa pagina" },
});
export function auditDeadUi(html) {
  const dead = [];
  for (const m of String(html).matchAll(/<button\b[^>]*>/g)) {
    const tag = m[0];
    const label = /aria-label="([^"]+)"/.exec(tag)?.[1] ?? null;
    const hasAction = /data-(do|publish|manual-done|copy|download|lib|stats|resume|release|combo|engine|shelf|kind|focus|episode|studio-mode|describe|plan|retry)/.test(tag)
      || /type="submit"/.test(tag) || /\bid="/.test(tag) || /disabled/.test(tag);
    if (!hasAction) dead.push({ tag: tag.slice(0, 120), label });
  }
  return dead;
}

// --- 4. Manual publish state machine ---------------------------------------
// Upload is always manual. The only transitions are package-ready and
// uploaded-by-Mirko; marking twice is a no-op (idempotent), unmarking needs
// an explicit action, and no channel (Instagram included) can be auto-queued.
export const MANUAL_STATES = Object.freeze(["ready", "package_ready", "uploaded_manual"]);
export function transitionManual(state, action) {
  const s = MANUAL_STATES.includes(state) ? state : "ready";
  if (action === "prepare_package") return s === "uploaded_manual" ? s : "package_ready";
  if (action === "mark_uploaded") return "uploaded_manual"; // idempotent
  if (action === "unmark_uploaded") return s === "uploaded_manual" ? "package_ready" : s;
  return s; // unknown/auto actions never move the state
}
export function publishControl(video, channel) {
  // One idempotency key per video+channel: a second tap cannot double-post.
  const key = `${video?.id ?? "?"}:${channel ?? "?"}`;
  const state = transitionManual(video?.manualState, "prepare_package");
  return {
    key,
    state,
    autoQueue: false,
    label: state === "uploaded_manual" ? MANUAL_WORDING.done : MANUAL_WORDING.ready,
    hint: MANUAL_WORDING.hint,
  };
}
export function wordingIsHonest(text) {
  return !/buffer|parte da solo|in coda sui canali|pubblica sui canali|carica da solo/i.test(String(text));
}

// --- 5. Auth before D1 -------------------------------------------------------
// Gate every /api/* route before the metered() wrapper writes usage to D1.
// Public exceptions: liveness health (no D1), signed video/frame URLs, and
// the runner token on its own engine/import/live routes only.
const RUNNER_PATHS = ["/api/engine-25d", "/api/engine-live", "/api/video-imports", "/api/video-imports/part"];
export function authDecision({ path, method = "GET", authorization = null, viewToken = null, runnerToken = null } = {}) {
  if (!String(path).startsWith("/api/")) return { allow: true, reason: "static" };
  if (path === "/api/health") return { allow: true, reason: "liveness-no-d1" };
  if (path.startsWith("/api/studio/video/") || path.startsWith("/api/studio/frame/"))
    return { allow: true, reason: "signed-url" };
  if (runnerToken && authorization === `Bearer ${runnerToken}` && RUNNER_PATHS.includes(path) && method !== "GET")
    return { allow: true, reason: "runner" };
  if (viewToken && authorization === `Bearer ${viewToken}`) return { allow: true, reason: "view-token" };
  return { allow: false, status: 401, reason: "unauthorized-before-d1" };
}
