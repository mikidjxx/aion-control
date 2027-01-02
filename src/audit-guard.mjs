// Guard audit unico lato sito (specchio di studio/audit_fix_guard_25d.py).
// Fail-closed: nodo sconosciuto = bloccato. Da chiamare PRIMA di ogni
// chiamata esterna del Worker (ZeroGPU, cervelli, immagini, GPU).
const VIETATI = new Set(["quandela", "oracle", "anyscale", "modal"]);
const SOLO_NON_COMMERCIALE = new Set(["kaggle", "next-u", "videoo"]);
const DIRITTI_NON_CONFERMATI = new Set(["clod", "agnes", "lightning", "bytez"]);
const MANUALI = new Set(["flow", "vids", "base44", "openart", "vidnoz", "colab"]);
const COMMERCIALI_NOTI = new Set([
  "locale", "hf-zerogpu", "gemini", "gemini-sorella", "gemini-fratello",
  "groq", "openrouter", "vaaya", "cloudflare-workers-ai",
  "cloudflare-workers", "tesser", "qbraid-sim-free", "github-actions",
  "kokoro", "piper",
]);
// Pool quota condivisi: un tetto per risorsa reale (ZeroGPU 300s/giorno).
export const POOL_QUOTA = {
  "hf-zerogpu": { tetto: 300, unita: "secondi" },
  groq: { tetto: 90, unita: "richieste" },
  openrouter: { tetto: 47, unita: "richieste" },
  "cloudflare-workers-ai": { tetto: 9000, unita: "neurons" },
};

export function canonico(nodo) {
  const n = String(nodo || "").trim().toLowerCase().replace(/[_\s]/g, "-");
  for (const [pref, can] of [["kaggle", "kaggle"], ["modal", "modal"],
    ["oracle", "oracle"], ["anyscale", "anyscale"], ["quandela", "quandela"],
    ["clod", "clod"], ["agnes", "agnes"], ["lightning", "lightning"],
    ["bytez", "bytez"], ["groq", "groq"], ["openrouter", "openrouter"],
    ["vaaya", "vaaya"], ["tesser", "tesser"], ["qbraid", "qbraid-sim-free"],
    ["next-u", "next-u"], ["videoo", "videoo"], ["base44", "base44"],
    ["vidnoz", "vidnoz"], ["colab", "colab"]]) {
    if (n === pref || n.startsWith(pref + "-")) return can;
  }
  if (n.includes("gemini-sorella")) return "gemini-sorella";
  if (n.includes("gemini-fratello")) return "gemini-fratello";
  if (n.startsWith("gemini")) return "gemini";
  if (n.includes("zerogpu") || ["hf-flux", "z-image-turbo",
      "qwen-image-2512", "wan-zerogpu"].includes(n)) return "hf-zerogpu";
  if (n === "cf-workers-ai" || n.startsWith("cloudflare-workers-ai"))
    return "cloudflare-workers-ai";
  if (n.includes("google-flow") || n === "flow") return "flow";
  if (n.includes("google-vids") || n === "vids") return "vids";
  if (/^(interno|internal|locale|local)/.test(n) ||
      /-(interno|locale|cpu)$/.test(n)) return "locale";
  return n;
}

export function guardCommerciale(nodo, { uso = "commerciale",
    automatico = true, dirittiConfermati = false } = {}) {
  const n = canonico(nodo);
  if (VIETATI.has(n)) return { ok: false, motivo: `${n}: vietato sempre` };
  if (automatico && MANUALI.has(n))
    return { ok: false, motivo: `${n}: solo manuale, mai automatico` };
  if (uso === "commerciale") {
    if (SOLO_NON_COMMERCIALE.has(n))
      return { ok: false, motivo: `${n}: solo test interno non commerciale` };
    if (DIRITTI_NON_CONFERMATI.has(n) && !dirittiConfermati)
      return { ok: false, motivo: `${n}: diritti commerciali non confermati` };
    if (MANUALI.has(n) && !automatico) return { ok: true, motivo: "manuale consentito" };
    if (DIRITTI_NON_CONFERMATI.has(n) && dirittiConfermati)
      return { ok: true, motivo: "diritti confermati esplicitamente" };
    if (!COMMERCIALI_NOTI.has(n))
      return { ok: false, motivo: `${n}: nodo non classificato (fail-closed)` };
  } else if (uso === "test-interno") {
    if (!COMMERCIALI_NOTI.has(n) && !SOLO_NON_COMMERCIALE.has(n) &&
        !DIRITTI_NON_CONFERMATI.has(n))
      return { ok: false, motivo: `${n}: nodo non classificato (fail-closed)` };
  } else return { ok: false, motivo: `uso sconosciuto: ${uso}` };
  return { ok: true, motivo: "ok", canonico: n };
}

// Gate unico prima della chiamata esterna: guard + quantita valida e
// entro il tetto del pool condiviso (la riserva persistente resta D1).
export function autorizzaChiamata(nodo, { uso = "commerciale",
    quantita = null, automatico = true, dirittiConfermati = false } = {}) {
  const g = guardCommerciale(nodo, { uso, automatico, dirittiConfermati });
  if (!g.ok) return { ok: false, motivo: g.motivo, nodo };
  const can = canonico(nodo);
  if (quantita !== null) {
    if (!(Number.isFinite(quantita) && quantita > 0))
      return { ok: false, motivo: "quantita deve essere > 0", nodo };
    const pool = POOL_QUOTA[can];
    if (!pool && can !== "locale")
      return { ok: false, motivo: `${can}: pool quota sconosciuto (fail-closed)`, nodo };
    if (pool && quantita > pool.tetto)
      return { ok: false, motivo: `${can}: quantita oltre tetto pool ${pool.tetto} ${pool.unita}`, nodo };
  }
  return { ok: true, motivo: "ok", nodo, canonico: can };
}
