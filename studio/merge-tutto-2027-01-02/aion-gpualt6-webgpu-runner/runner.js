// AION GPUAlt6 — WebGPU PC Runner dentro AION (zero installazioni, zero carta)
// Compute shader WGSL: arena vulcano SDF + personaggi, tile 8x8, fallback Canvas2D.
// Encode: WebCodecs VideoEncoder se presente, altrimenti MediaRecorder.
export const WGSL = /* wgsl */ `
struct U { time: f32, w: f32, h: f32, pad: f32 };
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var outTex: texture_storage_2d<rgba8unorm, write>;
fn sdCircle(p: vec2<f32>, c: vec2<f32>, r: f32) -> f32 { return length(p - c) - r; }
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
  let px = vec2<f32>(f32(id.x), f32(id.y));
  let uv = px / vec2<f32>(u.w, u.h);
  let p = vec2<f32>(uv.x * 2.0 - 1.0, (1.0 - uv.y) * 1.777 - 0.6);
  var col = mix(vec3<f32>(0.10,0.05,0.25), vec3<f32>(0.95,0.45,0.15), smoothstep(-0.4, 1.1, p.y));
  // vulcano + lava noise
  let volc = sdCircle(p, vec2<f32>(0.0, 0.55), 0.55);
  col = mix(vec3<f32>(0.16,0.10,0.20), col, smoothstep(-0.02, 0.02, volc));
  let lava = smoothstep(0.75, 0.95, hash(floor(p * 18.0) + floor(u.time * 2.0)));
  col += vec3<f32>(1.0, 0.35, 0.05) * lava * smoothstep(0.2, -0.4, p.y);
  // piattaforma + fossato turchese
  col = mix(vec3<f32>(0.05,0.65,0.70), col, smoothstep(-0.62, -0.58, p.y));
  col = mix(vec3<f32>(0.22,0.16,0.28), col, smoothstep(-0.45, -0.42, p.y));
  // Aion sx (blu squalo + criniera oro) bob; rivale dx (marrone, occhio rosso)
  let bob = sin(u.time * 4.0) * 0.03;
  let aion = sdCircle(p, vec2<f32>(-0.42, -0.05 + bob), 0.20);
  let mane = sdCircle(p, vec2<f32>(-0.42, 0.08 + bob), 0.24);
  col = mix(vec3<f32>(0.98,0.72,0.12), col, smoothstep(-0.01, 0.01, mane));
  col = mix(vec3<f32>(0.15,0.35,0.65), col, smoothstep(-0.01, 0.01, aion));
  let rival = sdCircle(p, vec2<f32>(0.45, 0.05), 0.32);
  col = mix(vec3<f32>(0.32,0.20,0.14), col, smoothstep(-0.01, 0.01, rival));
  let eye = sdCircle(p, vec2<f32>(0.38, 0.18), 0.035);
  col = mix(vec3<f32>(1.0,0.08,0.05), col, smoothstep(-0.005, 0.005, eye));
  textureStore(outTex, vec2<i32>(id.xy), vec4<f32>(col, 1.0));
}`;
export async function initRunner(canvas, statusEl) {
  const log = (m) => { if (statusEl) statusEl.textContent = m; };
  if (!navigator.gpu) { log('WebGPU assente: fallback Canvas2D'); return fallback(canvas); }
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) { log('Nessun adapter GPU: fallback Canvas2D'); return fallback(canvas); }
  const device = await adapter.requestDevice();
  const info = adapter.info || {};
  log(`GPU PC attiva: ${info.description || info.device || 'WebGPU'} — zero installazioni`);
  const ctx = canvas.getContext('webgpu');
  const format = navigator.gpu.getPreferredCanvasFormat();
  ctx.configure({ device, format, alphaMode: 'opaque' });
  const W = canvas.width, H = canvas.height;
  const tex = device.createTexture({ size: [W, H], format: 'rgba8unorm',
    usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_SRC });
  const uni = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  const pipe = device.createComputePipeline({ layout: 'auto',
    compute: { module: device.createShaderModule({ code: WGSL }), entryPoint: 'main' } });
  const bind = device.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [
    { binding: 0, resource: { buffer: uni } }, { binding: 1, resource: tex.createView() }] });
  const blit = device.createRenderPipeline({ layout: 'auto',
    vertex: { module: device.createShaderModule({ code:
      `@vertex fn vs(@builtin(vertex_index) i:u32)->@builtin(position) vec4<f32>{var p=array(vec2<f32>(-1.,-1.),vec2<f32>(3.,-1.),vec2<f32>(-1.,3.));return vec4<f32>(p[i],0.,1.);}` }),
      entryPoint: 'vs' },
    fragment: { module: device.createShaderModule({ code:
      `@group(0) @binding(0) var t:texture_2d<f32>; @fragment fn fs(@builtin(position) p:vec4<f32>)->@location(0) vec4<f32>{return textureLoad(t,vec2<i32>(p.xy),0);}` }),
      entryPoint: 'fs', targets: [{ format }] }, primitive: { topology: 'triangle-list' } });
  const blitBind = device.createBindGroup({ layout: blit.getBindGroupLayout(0),
    entries: [{ binding: 0, resource: tex.createView() }] });
  let frames = 0, t0 = performance.now();
  function frame(now) {
    device.queue.writeBuffer(uni, 0, new Float32Array([now / 1000, W, H, 0]));
    const enc = device.createCommandEncoder();
    const cp = enc.beginComputePass(); cp.setPipeline(pipe); cp.setBindGroup(0, bind);
    cp.dispatchWorkgroups(Math.ceil(W / 8), Math.ceil(H / 8)); cp.end();
    const rp = enc.beginRenderPass({ colorAttachments: [{ view: ctx.getCurrentTexture().createView(),
      loadOp: 'clear', storeOp: 'store', clearValue: { r: 0, g: 0, b: 0, a: 1 } }] });
    rp.setPipeline(blit); rp.setBindGroup(0, blitBind); rp.draw(3); rp.end();
    device.queue.submit([enc.finish()]); frames++;
    if (now - t0 > 2000) { log(`GPU PC: ${(frames * 1000 / (now - t0)).toFixed(1)} fps @${W}x${H} — benchmark salvabile in AION`); frames = 0; t0 = now; }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return { mode: 'webgpu', encode: () => encodeCanvas(canvas) };
}
function fallback(canvas) {
  const c = canvas.getContext('2d'); let t = 0;
  (function draw() { t += 0.03; const g = c.createLinearGradient(0, 0, 0, canvas.height);
    g.addColorStop(0, '#2a1450'); g.addColorStop(0.6, '#f2731a'); g.addColorStop(1, '#0aa6b0');
    c.fillStyle = g; c.fillRect(0, 0, canvas.width, canvas.height);
    c.fillStyle = '#f7b81f'; c.beginPath(); c.arc(canvas.width*0.29, canvas.height*0.42+Math.sin(t*4)*8, 70, 0, 7); c.fill();
    c.fillStyle = '#2659a6'; c.beginPath(); c.arc(canvas.width*0.29, canvas.height*0.46+Math.sin(t*4)*8, 56, 0, 7); c.fill();
    c.fillStyle = '#523324'; c.beginPath(); c.arc(canvas.width*0.72, canvas.height*0.40, 92, 0, 7); c.fill();
    c.fillStyle = '#ff140d'; c.beginPath(); c.arc(canvas.width*0.68, canvas.height*0.36, 10, 0, 7); c.fill();
    requestAnimationFrame(draw); })();
  return { mode: 'canvas2d-fallback', encode: () => encodeCanvas(canvas) };
}
export function encodeCanvas(canvas, seconds = 5) {
  // WebCodecs presente? segnalato; registrazione universale via captureStream+MediaRecorder.
  const hasWebCodecs = typeof VideoEncoder !== 'undefined';
  const stream = canvas.captureStream(30);
  const rec = new MediaRecorder(stream, { mimeType: 'video/webm;codecs=vp9' });
  const chunks = []; rec.ondataavailable = (e) => chunks.push(e.data);
  return new Promise((res) => { rec.onstop = () => res({ blob: new Blob(chunks, { type: 'video/webm' }), hasWebCodecs });
    rec.start(); setTimeout(() => rec.stop(), seconds * 1000); });
}
