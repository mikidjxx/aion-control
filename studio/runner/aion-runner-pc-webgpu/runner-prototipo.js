"use strict";
/* AION Runner PC — prototipo locale WebGPU/WebCodecs.
   Shell pagina (da servire da aion-control, es. #runner): canvas #cv 720x1280,
   bottoni #btnBench #btnRender #btnReport #btnVideo #btnUpload,
   input #endpoint (url) e #token (password, autocomplete=off), <pre id="log">.
   Nessun account, nessuna spesa, nessun upload automatico.
   Token: solo in memoria, mai localStorage, mai in URL, azzerato dopo l'invio. */
const $ = id => document.getElementById(id);
const logEl = $("log");
const report = { schema: "aion-runner-report/1", job_id: "arena-shot2-benchmark-v1",
  quando: new Date().toISOString(), user_agent: navigator.userAgent,
  webgpu: null, webcodecs: null, render: null, encode: null };
let videoBlob = null, videoName = "aion-shot2-prototipo.bin";
function log(s) { logEl.textContent += "\n" + s; }
function download(blob, name) { const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000); }

async function benchmark() {
  log("— Benchmark —");
  const wg = { supportato: !!navigator.gpu };
  if (navigator.gpu) {
    try {
      const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
      wg.adapter = !!adapter;
      if (adapter) {
        const info = adapter.info || {};
        wg.info = { vendor: info.vendor || null, architecture: info.architecture || null,
          device: info.device || null, description: info.description || null };
        wg.features = [...adapter.features].slice(0, 40);
        wg.limiti = { maxTextureDimension2D: adapter.limits.maxTextureDimension2D,
          maxBufferSize: adapter.limits.maxBufferSize };
        const dev = await adapter.requestDevice();
        wg.device_ok = true; dev.destroy();
      }
    } catch (e) { wg.errore = String(e); }
  }
  report.webgpu = wg; log("WebGPU: " + JSON.stringify(wg));
  const wc = { supportato: typeof VideoEncoder !== "undefined", config: null };
  if (wc.supportato) {
    for (const codec of ["avc1.640028", "avc1.42001f"]) {
      try {
        const c = { codec, width: 720, height: 1280, bitrate: 8000000,
          framerate: 30, hardwareAcceleration: "prefer-hardware" };
        const r = await VideoEncoder.isConfigSupported(c);
        if (r.supported) { wc.config = c; break; }
      } catch (e) { /* prova il prossimo codec */ }
    }
  }
  report.webcodecs = wc; log("WebCodecs: " + JSON.stringify(wc));
  log("MediaRecorder MP4: " + (typeof MediaRecorder !== "undefined" &&
    MediaRecorder.isTypeSupported("video/mp4") ? "sì" : "no"));
  $("btnReport").disabled = false;
  return report;
}

/* Render sintetico shot 2: 7 strati con parallasse truck, soggetti ai box attesi
   della spec strati v3. Dimostra pipeline/encode/gate, NON è il render 3D finale. */
function disegna(ctx, t) { // t 0..1 truck-right
  const W = 720, H = 1280, pan = t * 46;
  const strati = [
    { f: 0.08, col: "#2a1b4d", y: 0,   h: 640 },
    { f: 0.22, col: "#4a2545", y: 330, h: 330 },
    { f: 0.42, col: "#5b3350", y: 520, h: 190 },
    { f: 0.50, col: "#6e3b4a", y: 620, h: 130 },
    { f: 0.62, col: "#123a4a", y: 760, h: 150 },
    { f: 1.00, col: "#7a4a2b", y: 880, h: 400 }];
  for (const s of strati) {
    ctx.fillStyle = s.col; ctx.fillRect(0, s.y, W, s.h);
    ctx.fillStyle = "rgba(255,255,255,.14)";
    const off = -(pan * s.f) % 90;
    for (let x = off - 90; x < W; x += 90) ctx.fillRect(x, s.y + 18, 44, 10);
  }
  ctx.fillStyle = "#0e2a38"; ctx.beginPath(); // pinna megalodonte unico
  const fx = 120 - pan * 0.62;
  ctx.moveTo(fx, 800); ctx.lineTo(fx + 34, 724); ctx.lineTo(fx + 66, 800);
  ctx.closePath(); ctx.fill();
  function soggetto(box, col, occhioRosso) {
    const [x0, y0, x1, y1] = box, w = x1 - x0, h = y1 - y0;
    ctx.fillStyle = "rgba(0,0,0,.35)"; ctx.beginPath();
    ctx.ellipse((x0 + x1) / 2, y1 + 8, w * 0.42, 12, 0, 0, 7); ctx.fill();
    ctx.fillStyle = col; ctx.fillRect(x0 + w * 0.22, y0 + h * 0.3, w * 0.56, h * 0.7);
    ctx.beginPath(); ctx.arc((x0 + x1) / 2, y0 + h * 0.17, w * 0.3, 0, 7); ctx.fill();
    if (occhioRosso) { ctx.fillStyle = "#ff2a1a"; ctx.beginPath();
      ctx.arc((x0 + x1) / 2 - w * 0.1, y0 + h * 0.16, 7, 0, 7); ctx.fill(); }
  }
  soggetto([93, 703, 193, 920], "#1fa8a0", false);   // Aion sinistra
  soggetto([509, 581, 663, 920], "#3d3d4d", true);   // rivale destra, occhio rosso
  ctx.fillStyle = "rgba(10,6,18,.85)";               // foreground bordi screen-space
  ctx.fillRect(0, 0, 26, H); ctx.fillRect(W - 26, 0, 26, H); ctx.fillRect(0, H - 40, W, 40);
}

async function render() {
  if (!report.webgpu) await benchmark();
  const cv = $("cv"), ctx = cv.getContext("2d");
  const FRAME = 42, FPS = 30, t0 = performance.now();
  const chunks = []; let enc = null, encErr = null;
  const cfg = report.webcodecs && report.webcodecs.config;
  if (cfg) {
    enc = new VideoEncoder({ output: c => chunks.push(c), error: e => { encErr = String(e); } });
    enc.configure(cfg);
  }
  for (let i = 0; i < FRAME; i++) {
    disegna(ctx, i / (FRAME - 1));
    if (enc && !encErr) {
      const vf = new VideoFrame(cv, { timestamp: Math.round(i * 1e6 / FPS),
        duration: Math.round(1e6 / FPS) });
      enc.encode(vf, { keyFrame: i % 30 === 0 }); vf.close();
      while (enc.encodeQueueSize > 8) await new Promise(r => setTimeout(r, 5));
    }
    if (i % 7 === 0) await new Promise(r => requestAnimationFrame(r));
  }
  let byte = 0;
  if (enc) {
    await enc.flush(); enc.close();
    const parti = [];
    for (const c of chunks) { const b = new Uint8Array(c.byteLength);
      c.copyTo(b); parti.push(b); byte += b.length; }
    videoBlob = new Blob(parti, { type: "video/h264" });
    videoName = "aion-shot2-prototipo.h264";
  }
  const ms = performance.now() - t0;
  report.render = { frame: FRAME, fps: FPS, ms: Math.round(ms),
    fps_effettivi: +(FRAME / (ms / 1000)).toFixed(1),
    nota: "render sintetico 2.5D a strati: prova pipeline, non qualita finale" };
  report.encode = { webcodecs: !!cfg, chunk: chunks.length, byte, errore: encErr,
    contenitore: cfg ? "chunk H.264 grezzi (MP4 richiede muxer vendorizzato nel sito)"
                     : "nessuno: WebCodecs H.264 non supportato" };
  log("Render: " + JSON.stringify(report.render));
  log("Encode: " + JSON.stringify(report.encode));
  $("btnReport").disabled = false; $("btnVideo").disabled = !videoBlob;
}

async function upload() {
  const ep = $("endpoint").value.trim(), tok = $("token").value.trim();
  if (!videoBlob) { log("Niente da ricaricare: prima premi Render."); return; }
  if (!ep) { log("DRY-RUN: invierei job_id=" + report.job_id + ", report JSON, " +
    videoName + " (" + videoBlob.size + " byte). Nessun invio fatto."); return; }
  if (!ep.startsWith("https://")) { log("BLOCCATO: endpoint non HTTPS."); return; }
  if (!tok) { log("BLOCCATO: token mancante."); return; }
  const fd = new FormData();
  fd.append("job_id", report.job_id);
  fd.append("report_json", new Blob([JSON.stringify(report)],
    { type: "application/json" }), "report.json");
  fd.append("video_mp4", videoBlob, videoName);
  try {
    const r = await fetch(ep, { method: "POST",
      headers: { Authorization: "Bearer " + tok }, body: fd });
    log("Upload HTTP " + r.status);
  } catch (e) { log("Upload fallito: " + e); }
  $("token").value = ""; // token mai conservato
}

$("btnBench").onclick = benchmark;
$("btnRender").onclick = render;
$("btnUpload").onclick = upload;
$("btnReport").onclick = () => download(
  new Blob([JSON.stringify(report, null, 1)], { type: "application/json" }),
  "aion-runner-report.json");
$("btnVideo").onclick = () => { if (videoBlob) download(videoBlob, videoName); };
