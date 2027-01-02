import test from "node:test";
import assert from "node:assert/strict";
import { parseChannelPage, parseFeed, parseCountText, nextSlot, ytDue, youtubeTick, YT_READ_EVERY } from "../src/youtube-public.mjs";

test("parseChannelPage: channelId, nome, iscritti", () => {
  const html = `<meta property="og:title" content="AionStudio"><script>{"channelId":"UCabcdefghijklmnopqrstuv","subscriberCountText":{"simpleText":"1,2 mila iscritti"},"videosCountText":{"runs":[{"text":"11 video"}]}}</script>`;
  const p = parseChannelPage(html);
  assert.equal(p.channelId, "UCabcdefghijklmnopqrstuv");
  assert.equal(p.name, "AionStudio");
  assert.equal(p.subscribersApprox, 1200);
  assert.equal(p.videosText, "11 video");
});
test("parseCountText formati IT/EN", () => {
  assert.equal(parseCountText("345 iscritti"), 345);
  assert.equal(parseCountText("12K subscribers"), 12000);
  assert.equal(parseCountText("1,5 milioni di iscritti"), 1500000);
  assert.equal(parseCountText(null), null);
  assert.equal(parseCountText("iscritti"), null);
});
test("parseFeed: video, views, likes; entry rotta saltata", () => {
  const xml = `<feed><entry><yt:videoId>I550ypbJJSU</yt:videoId><title>Leopard &amp; Tiger</title><published>2026-12-31T10:00:00+00:00</published><media:community><media:starRating count="42" average="5"/><media:statistics views="1234"/></media:community></entry><entry><title>senza id</title></entry></feed>`;
  const v = parseFeed(xml);
  assert.equal(v.length, 1);
  assert.equal(v[0].title, "Leopard & Tiger");
  assert.equal(v[0].views, 1234);
  assert.equal(v[0].likes, 42);
});
test("slot 3 ore allineati e due", () => {
  const t = Date.UTC(2027, 0, 2, 1, 42);
  assert.equal(nextSlot(t) - t <= YT_READ_EVERY, true);
  assert.equal(nextSlot(t) % YT_READ_EVERY, 0);
  assert.equal(ytDue(null, t), true);
  assert.equal(ytDue(t + 1000, t), false);
  assert.equal(ytDue(t - 1000, t), true);
});
function fakeDb(nextAt) {
  const calls = [];
  return { calls,
    prepare(q) { return { q, bind(...a) { this.a = a; return this; },
      async first() { return nextAt == null ? null : { next_at: nextAt }; },
      async run() { calls.push(this.q); return {}; } }; },
    async batch(stmts) { calls.push(...stmts.map(s => s.q || s)); return stmts.map(() => ({ results: [] })); } };
}
const page = `<meta property="og:title" content="AionStudio">{"channelId":"UCabcdefghijklmnopqrstuv"}`;
const feed = `<feed><entry><yt:videoId>abcDEF12345</yt:videoId><title>X</title><published>2027-01-01T00:00:00Z</published><media:statistics views="10"/></entry></feed>`;
const fetcher = async url => ({ ok: true, status: 200, text: async () => url.includes("feeds") ? feed : page });
test("tick scaduto: legge e salva, prossimo slot 3h", async () => {
  const now = Date.UTC(2027, 0, 2, 1, 42);
  const r = await youtubeTick({ DB: fakeDb(null) }, { now, fetcher });
  assert.equal(r.did, "read"); assert.equal(r.videos, 1); assert.equal(r.views, 10);
  assert.equal(r.next_at % YT_READ_EVERY, 0);
});
test("tick non scaduto: nessuna lettura", async () => {
  const now = Date.UTC(2027, 0, 2, 1, 42);
  let fetched = 0;
  const r = await youtubeTick({ DB: fakeDb(now + 3600000) }, { now, fetcher: async () => { fetched++; throw Error("no"); } });
  assert.equal(r.did, "nothing"); assert.equal(fetched, 0);
});
test("tick errore HTTP: failed onesto, retry 30min", async () => {
  const now = Date.UTC(2027, 0, 2, 1, 42);
  const r = await youtubeTick({ DB: fakeDb(null) }, { now, fetcher: async () => ({ ok: false, status: 403, text: async () => "" }) });
  assert.equal(r.did, "failed"); assert.match(r.error, /403/);
});
