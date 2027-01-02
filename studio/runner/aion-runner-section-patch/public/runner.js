"use strict";
/* AION #runner pagina PC. Token monouso solo in memoria (mai storage/URL),
   azzerato dopo upload. Muxer vendorizzato AionMp4Muxer, niente CDN. */
const $ = id => document.getElementById(id);
const report = { schema: "aion-runner-report/1", quando: new Date().toISOString(),
  user_agent: navigator.userAgent, webgpu: null, webcodecs: null, render: null };
let job = null, uploadToken = null, mp4Blob = null;
const log = s => { $("log").textContent += "\n" + s; };

async function benchmark() {
  const wg = { supportato: !!navigator.gpu };
  if (navigator.gpu) {
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
    wg.adapter = !!adapter;
    if (adapter) {
      const i = adapter.info || {};
      wg.info = { vendor: i.vendor || null, architecture: i.architecture || null, device: i.device || null };
      wg.limiti = { maxTextureDimension2D: adapter.limits.maxTextureDimension2D, maxBufferSize: adapter.limits.maxBufferSize };
    }
  }
  report.webgpu = wg; log("WebGPU: " + JSON.stringify(wg));
  const wc = { supportato: typeof VideoEncoder !== "undefined", config: null };
  if (wc.supportato) for (const codec of ["avc1.640028", "avc1.42001f"]) {
    const c = { codec, width: 720, height: 1280, bitrate: 8000000, framerate: 30,
      hardwareAcceleration: "prefer-hardware", avc: { format: "avc" } };
    if ((await VideoEncoder.isConfigSupported(c)).supported) { wc.config = c; break; }
  }
  report.webcodecs = wc; log("WebCodecs: " + JSON.stringify(wc));
  $("btnReport").disabled = false;
  return report;
}

async function scaricaJob() {
  const list = await (await fetch("/api/runner/jobs", { credentials: "same-origin" })).json();
  if (!list.jobs?.length) { log("Nessun job pendente."); return; }
  const r = await fetch("/api/runner/jobs/" + encodeURIComponent(list.jobs[0].id), { credentials: "same-origin" });
  if (!r.ok) { log("Job non scaricabile: " + r.status); return; }
  job = await r.json(); uploadToken = job.upload_token; // solo memoria
  report.job_id = job.manifest.job_id;
  log("Job " + report.job_id + " scaricato, token monouso valido 15 min.");
  $("btnRender").disabled = false;
}

/* Render sintetico 7 strati shot2 (pipeline/gate). Il render 3D v003 sostituisce
   disegna() mantenendo encode/mux/upload identici. */
function disegna(ctx, t) {
  const W = 720, H = 1280, pan = t * 46;
  const strati = [[0.08,"#2a1b4d",0,640],[0.22,"#4a2545",330,330],[0.42,"#5b3350",520,190],
    [0.50,"#6e3b4a",620,130],[0.62,"#123a4a",760,150],[1.00,"#7a4a2b",880,400]];
  for (const [f, col, y, h] of strati) {
    ctx.fillStyle = col; ctx.fillRect(0, y, W, h);
    ctx.fillStyle = "rgba(255,255,255,.14)";
    const off = -(pan * f) % 90;
    for (let x = off - 90; x < W; x += 90) ctx.fillRect(x, y + 18, 44, 10);
  }
  ctx.fillStyle = "#0e2a38"; ctx.beginPath(); // pinna: esattamente 1 megalodonte
  const fx = 120 - pan * 0.62;
  ctx.moveTo(fx, 800); ctx.lineTo(fx + 34, 724); ctx.lineTo(fx + 66, 800); ctx.closePath(); ctx.fill();
  const soggetto = (box, col) => { const [x0,y0,x1,y1] = box;
    ctx.fillStyle = "rgba(0,0,0,.35)"; ctx.beginPath();
    ctx.ellipse((x0+x1)/2, y1+8, (x1-x0)*0.42, 12, 0, 0, 7); ctx.fill();
    ctx.fillStyle = col; ctx.fillRect(x0+(x1-x0)*0.22, y0, (x1-x0)*0.56, y1-y0); };
  soggetto([93,703,193,920], "#19b8a6");   // Aion sinistra
  soggetto([509,581,663,920], "#5b4a3a");  // rivale destra, scala ~1.615
}

async function renderEncode() {
  if (!report.webcodecs) await benchmark();
  const cfg = report.webcodecs.config;
  if (!cfg) { log("WebCodecs H.264 non supportato: fallback MediaRecorder da valutare."); return; }
  const ctx = $("cv").getContext("2d");
  const samples = []; let avcC = null;
  const encoder = new VideoEncoder({
    output: (chunk, meta) => {
      if (meta?.decoderConfig?.description) avcC = new Uint8Array(meta.decoderConfig.description);
      const data = new Uint8Array(chunk.byteLength); chunk.copyTo(data);
      samples.push({ data, keyframe: chunk.type === "key", durationUs: chunk.duration ?? 33333 });
    },
    error: e => log("Encoder error: " + e),
  });
  encoder.configure(cfg);
  const frames = 42, t0 = performance.now();
  for (let i = 0; i < frames; i++) {
    disegna(ctx, i / (frames - 1));
    const frame = new VideoFrame($("cv"), { timestamp: Math.round(i * 1e6 / 30), duration: 33333 });
    while (encoder.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 5)); // backpressure
    encoder.encode(frame, { keyFrame: i % 30 === 0 }); frame.close();
  }
  await encoder.flush(); encoder.close();
  const mp4 = AionMp4Muxer.muxMp4({ width: 720, height: 1280, fps: 30, avcC, samples });
  mp4Blob = new Blob([mp4], { type: "video/mp4" });
  report.render = { frames, samples: samples.length, mp4_bytes: mp4.length,
    ms: Math.round(performance.now() - t0), faststart: true };
  log("MP4 pronto: " + JSON.stringify(report.render));
  $("btnUpload").disabled = false;
}

async function upload() {
  if (!mp4Blob || !uploadToken) { log("Manca MP4 o token: riscarica il job."); return; }
  const form = new FormData();
  form.set("job_id", job.manifest.job_id);
  form.set("manifest_sha256", job.manifest_sha256);
  form.set("report_json", JSON.stringify(report));
  form.set("video_mp4", mp4Blob, job.manifest.job_id + ".mp4");
  const r = await fetch("/api/runner/upload", { method: "POST", body: form,
    headers: { Authorization: "Bearer " + uploadToken } });
  uploadToken = null; // monouso, azzerato comunque
  log("Upload: " + r.status + " " + (await r.text()));
  $("btnUpload").disabled = true;
}

$("btnBench").onclick = benchmark;
$("btnJob").onclick = scaricaJob;
$("btnRender").onclick = renderEncode;
$("btnUpload").onclick = upload;
$("btnReport").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }));
  a.download = "aion-runner-report.json"; a.click();
};
