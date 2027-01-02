import { test } from "node:test";
import assert from "node:assert/strict";
import {
  normalizeStats, auditDeadUi, UI_ACTIONS, transitionManual,
  publishControl, wordingIsHonest, authDecision, MANUAL_WORDING,
} from "../src/site-honesty.mjs";

// Real backend shape: service (not id), metrics nested per post.
const chan = {
  channels: [
    { service: "youtube", ready: true, read_at: 1000, daily: [{ day: "2027-01-01", posts: 11, views: 700 }, { day: "2027-01-02", posts: 11, views: 784 }],
      posts: [{ title: "Robot pilot", url: "https://youtu.be/x", metrics: { views: 261, reactions: 9 } },
              { title: "T-Rex", metrics: { views: 246, reactions: 7 } },
              { title: "No metrics yet", metrics: null }] },
    { service: "tiktok", ready: false, read_at: null, daily: [], posts: [] },
  ],
};

test("stats: service/id and metrics.views shape mismatch fixed", () => {
  const { cards, performance } = normalizeStats(chan);
  const yt = cards.find((c) => c.id === "youtube");
  assert.equal(yt.views, 507);
  assert.equal(yt.likes, 16);
  assert.equal(yt.videos, 3);
  assert.equal(performance[0].title, "Robot pilot");
  assert.equal(performance[0].views, 261);
  assert.equal(performance[0].channel, "youtube");
});

test("stats: missing numbers stay null, snapshot only labelled stale", () => {
  const { cards } = normalizeStats(chan, { known: { tiktok: { likes: 17, videos: 11, date: "1 gen 2027" } } });
  const tt = cards.find((c) => c.id === "tiktok");
  assert.equal(tt.views, null);
  assert.equal(tt.likes, null); // never backfilled as live
  assert.equal(tt.snapshot.stale, true);
  assert.match(tt.snapshot.label, /non è il dato live/);
  const ig = cards.find((c) => c.id === "instagram");
  assert.deepEqual([ig.views, ig.likes, ig.videos, ig.snapshot], [null, null, null, null]);
});

test("stats: range switch actually slices the daily series", () => {
  const daily = Array.from({ length: 30 }, (_, i) => ({ day: `2026-12-${String(i + 1).padStart(2, "0")}`, posts: 1, views: i }));
  const snap = { channels: [{ service: "youtube", ready: true, read_at: 1, daily, posts: [] }] };
  assert.equal(normalizeStats(snap, { rangeDays: 7 }).cards[0].daily.length, 7);
  assert.equal(normalizeStats(snap, { rangeDays: 30 }).cards[0].daily.length, 30);
});

test("dead UI: bell/help without data-do are caught, wired ones pass", () => {
  const dead = auditDeadUi('<button class="icon-btn" aria-label="Notifiche">x</button><button data-do="notifications" aria-label="Notifiche">x</button><button type="submit">Ok</button>');
  assert.equal(dead.length, 1);
  assert.equal(dead[0].label, "Notifiche");
  assert.ok(UI_ACTIONS.notifications && UI_ACTIONS.help);
});

test("manual publish: idempotent, no auto-queue, explicit unmark only", () => {
  assert.equal(transitionManual("ready", "mark_uploaded"), "uploaded_manual");
  assert.equal(transitionManual("uploaded_manual", "mark_uploaded"), "uploaded_manual");
  assert.equal(transitionManual("uploaded_manual", "prepare_package"), "uploaded_manual");
  assert.equal(transitionManual("uploaded_manual", "unmark_uploaded"), "package_ready");
  assert.equal(transitionManual("ready", "auto_publish"), "ready");
  const c = publishControl({ id: 42 }, "instagram");
  assert.equal(c.autoQueue, false);
  assert.equal(c.key, "42:instagram");
  assert.equal(c.label, MANUAL_WORDING.ready);
});

test("wording: Buffer/auto promises rejected, manual wording honest", () => {
  assert.equal(wordingIsHonest("Metti in coda sui canali, parte da solo via Buffer"), false);
  assert.equal(wordingIsHonest(MANUAL_WORDING.hint), true);
});

test("auth: unauthenticated /api rejected before D1, exceptions narrow", () => {
  for (const path of ["/api/growth", "/api/studio", "/api/roadmap", "/api/focus", "/api/sites", "/api/local-jobs", "/api/infrastructure", "/api/tracks", "/api/studio/channels"])
    assert.equal(authDecision({ path }).allow, false, path);
  assert.equal(authDecision({ path: "/api/health" }).allow, true);
  assert.equal(authDecision({ path: "/api/studio/video/abc?sig=1" }).allow, true);
  assert.equal(authDecision({ path: "/api/growth", authorization: "Bearer T", viewToken: "T" }).allow, true);
  assert.equal(authDecision({ path: "/api/engine-25d", method: "POST", authorization: "Bearer R", runnerToken: "R" }).allow, true);
  assert.equal(authDecision({ path: "/api/growth", method: "POST", authorization: "Bearer R", runnerToken: "R" }).allow, false);
  assert.equal(authDecision({ path: "/api/engine-25d", method: "GET", authorization: "Bearer R", runnerToken: "R" }).allow, false);
  assert.equal(authDecision({ path: "/" }).allow, true);
});
