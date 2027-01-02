// Dati pubblici YouTube senza chiavi, senza OAuth, senza Buffer.
// Fonte: pagina pubblica del canale (channelId, iscritti testuali se esposti)
// + feed RSS ufficiale youtube.com/feeds/videos.xml (ultimi video, views per video).
// Aggiornamento al massimo ogni 3 ore dal cron esistente del Worker (nessun 6° cron).
export const YT_HANDLE = "@AION-STUDIO-i7z";
export const YT_CHANNEL_ID = "UCYM5YfCa_PmpUA_Z2V-nxow"; // pubblico, verificato dalla pagina canale 2027-01-02
export const YT_CHANNEL_URL = "https://www.youtube.com/" + YT_HANDLE;
export const YT_READ_EVERY = 3 * 3600000; // 3 ore
export const YT_RETRY = 30 * 60000; // errore: riprova dopo 30 minuti, dati vecchi restano
export const YT_SCHEMA = [
  "CREATE TABLE IF NOT EXISTS youtube_public_channel(handle TEXT PRIMARY KEY,channel_id TEXT,name TEXT,subscribers_text TEXT,subscribers_approx INTEGER,videos_text TEXT,read_at INTEGER,next_at INTEGER NOT NULL,error TEXT) WITHOUT ROWID",
  "CREATE TABLE IF NOT EXISTS youtube_public_videos(video_id TEXT PRIMARY KEY,title TEXT NOT NULL,url TEXT NOT NULL,published_at INTEGER,views INTEGER,likes INTEGER,seen_at INTEGER NOT NULL) WITHOUT ROWID",
  "CREATE TABLE IF NOT EXISTS youtube_public_days(day TEXT PRIMARY KEY,videos INTEGER NOT NULL,views INTEGER,read_at INTEGER NOT NULL) WITHOUT ROWID",
];
const unescapeHtml = s => String(s ?? "")
  .replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'")
  .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").trim();
const romeDay = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit" });
export const ytDayOf = t => romeDay.format(t);
// Prossimo confine di 3 ore (UTC): letture allineate, mai più spesso di 3 ore.
export const nextSlot = now => Math.ceil((now + 1) / YT_READ_EVERY) * YT_READ_EVERY;
export const ytDue = (nextAt, now) => !nextAt || nextAt <= now;
// "1,2 mila iscritti" / "12K subscribers" -> numero approssimato dichiarato come tale.
export function parseCountText(text) {
  if (!text) return null;
  const m = String(text).replace(/\s/g, "").match(/([\d.,]+)(mila|milioni|milione|k|m|b)?/i);
  if (!m) return null;
  let n = parseFloat(m[1].replace(/\.(?=\d{3}\b)/g, "").replace(",", "."));
  if (!Number.isFinite(n)) return null;
  const mult = { mila: 1e3, k: 1e3, milioni: 1e6, milione: 1e6, m: 1e6, b: 1e9 }[(m[2] || "").toLowerCase()] || 1;
  return Math.round(n * mult);
}
export function parseChannelPage(html) {
  const s = String(html ?? "");
  const channelId = s.match(/"channelId":"(UC[\w-]{22})"/)?.[1]
    || s.match(/youtube\.com\/channel\/(UC[\w-]{22})/)?.[1] || null;
  const name = unescapeHtml(s.match(/<meta property="og:title" content="([^"]+)"/)?.[1] || "") || null;
  const subscribersText = unescapeHtml(
    s.match(/"subscriberCountText":\{"simpleText":"([^"]+)"/)?.[1]
    || s.match(/"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"([^"]+)"/)?.[1] || "") || null;
  const videosText = unescapeHtml(s.match(/"videosCountText":\{"runs":\[\{"text":"([^"]+)"/)?.[1] || "") || null;
  return { channelId, name, subscribersText, subscribersApprox: parseCountText(subscribersText), videosText };
}
export function parseFeed(xml) {
  const s = String(xml ?? "");
  const videos = [];
  for (const entry of s.split("<entry>").slice(1)) {
    const id = entry.match(/<yt:videoId>([\w-]{6,20})<\/yt:videoId>/)?.[1];
    if (!id) continue;
    const title = unescapeHtml(entry.match(/<title>([^<]*)<\/title>/)?.[1] || "Video senza titolo");
    const published = entry.match(/<published>([^<]+)<\/published>/)?.[1];
    const views = entry.match(/<media:statistics views="(\d+)"/)?.[1];
    const likes = entry.match(/<media:starRating count="(\d+)"/)?.[1];
    videos.push({
      video_id: id, title, url: "https://www.youtube.com/shorts/" + id,
      published_at: published ? Date.parse(published) || null : null,
      views: views == null ? null : Number(views),
      likes: likes == null ? null : Number(likes),
    });
  }
  return videos;
}
async function getText(fetcher, url) {
  const r = await fetcher(url, {
    signal: AbortSignal.timeout(12000),
    headers: { Accept: "text/html,application/atom+xml", "Accept-Language": "it-IT,it;q=0.9,en;q=0.8", "User-Agent": "AION-Control/1.0 (+https://aion-control.mikistassi97.workers.dev)" },
  });
  if (!r.ok) throw Error("YouTube HTTP " + r.status);
  const text = await r.text();
  if (text.length > 4000000) throw Error("YouTube risposta troppo grande");
  return text;
}
// Chiamata dal cron esistente (ogni 5 min): legge solo se scadute le 3 ore.
// Upload resta manuale di Mirko: qui si leggono solo dati pubblici.
export async function youtubeTick(env, { now = Date.now(), fetcher = fetch } = {}) {
  const db = env?.DB;
  if (!db || env.AION_PAUSED === "true") return { did: "nothing" };
  await db.batch(YT_SCHEMA.map(q => db.prepare(q)));
  const row = await db.prepare("SELECT next_at FROM youtube_public_channel WHERE handle=?").bind(YT_HANDLE).first();
  if (!ytDue(row?.next_at, now)) return { did: "nothing", next_at: row.next_at };
  // Prenota il turno: un tick interrotto riprova dopo YT_RETRY, non martella YouTube.
  await db.prepare("INSERT INTO youtube_public_channel(handle,next_at) VALUES(?1,?2) ON CONFLICT(handle) DO UPDATE SET next_at=?2")
    .bind(YT_HANDLE, now + YT_RETRY).run();
  try {
    // La pagina handle può dare 429: il feed RSS resta la fonte principale.
    let page = { channelId: YT_CHANNEL_ID, name: null, subscribersText: null, subscribersApprox: null, videosText: null };
    try { const p = parseChannelPage(await getText(fetcher, YT_CHANNEL_URL)); if (p.channelId) page = p; } catch { /* fallback feed */ }
    const videos = parseFeed(await getText(fetcher, "https://www.youtube.com/feeds/videos.xml?channel_id=" + page.channelId));
    const totalViews = videos.every(v => v.views == null) ? null : videos.reduce((a, v) => a + (v.views || 0), 0);
    await db.batch([
      db.prepare(`INSERT INTO youtube_public_channel(handle,channel_id,name,subscribers_text,subscribers_approx,videos_text,read_at,next_at,error)
        VALUES(?1,?2,?3,?4,?5,?6,?7,?8,NULL) ON CONFLICT(handle) DO UPDATE SET channel_id=?2,name=COALESCE(?3,name),subscribers_text=COALESCE(?4,subscribers_text),subscribers_approx=COALESCE(?5,subscribers_approx),videos_text=COALESCE(?6,videos_text),read_at=?7,next_at=?8,error=NULL`)
        .bind(YT_HANDLE, page.channelId, page.name, page.subscribersText, page.subscribersApprox, page.videosText, now, nextSlot(now)),
      ...videos.map(v => db.prepare(`INSERT INTO youtube_public_videos VALUES(?1,?2,?3,?4,?5,?6,?7)
        ON CONFLICT(video_id) DO UPDATE SET title=?2,url=?3,published_at=?4,views=COALESCE(?5,views),likes=COALESCE(?6,likes),seen_at=?7`)
        .bind(v.video_id, v.title, v.url, v.published_at, v.views, v.likes, now)),
      db.prepare("INSERT OR REPLACE INTO youtube_public_days VALUES(?1,?2,?3,?4)")
        .bind(ytDayOf(now), videos.length, totalViews, now),
    ]);
    return { did: "read", videos: videos.length, views: totalViews, next_at: nextSlot(now) };
  } catch (e) {
    const error = String(e?.message ?? "Lettura YouTube non riuscita").slice(0, 160);
    await db.prepare("UPDATE youtube_public_channel SET error=?,next_at=? WHERE handle=?")
      .bind(error, now + YT_RETRY, YT_HANDLE).run().catch(() => {});
    return { did: "failed", error };
  }
}
export async function youtubeSnapshot(env, now = Date.now()) {
  const db = env?.DB;
  if (!db) return null;
  try {
    const [c, v, d] = await db.batch([
      db.prepare("SELECT * FROM youtube_public_channel WHERE handle=?").bind(YT_HANDLE),
      db.prepare("SELECT * FROM youtube_public_videos ORDER BY published_at DESC LIMIT 30"),
      db.prepare("SELECT * FROM youtube_public_days ORDER BY day DESC LIMIT 31"),
    ]);
    const ch = c.results?.[0] ?? null;
    return {
      handle: YT_HANDLE, url: YT_CHANNEL_URL, source: "youtube-public-rss",
      read_every_hours: 3, read_at: ch?.read_at ?? null, next_at: ch?.next_at ?? null,
      error: ch?.error ?? null, name: ch?.name ?? null,
      subscribers_text: ch?.subscribers_text ?? null,
      subscribers_approx: ch?.subscribers_approx ?? null, // approssimato: YouTube lo espone arrotondato
      videos_text: ch?.videos_text ?? null,
      videos: (v.results ?? []).map(x => ({ id: x.video_id, title: x.title, url: x.url, sent_at: x.published_at, metrics: x.views == null && x.likes == null ? null : { views: x.views, likes: x.likes } })),
      daily: (d.results ?? []).map(x => ({ day: x.day, posts: x.videos, views: x.views })).reverse(),
      note: "Views = somma ultimi video nel feed pubblico, non totale canale. Metriche assenti restano —, mai inventate.",
    };
  } catch { return null; }
}
