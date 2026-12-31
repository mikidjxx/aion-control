// Render the before/after/style proof sheet headless (chrome + SwiftShader).
// Usage: node render-proof.mjs [out.png]   (paths default to Mirko's tools/)
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const here = path.dirname(fileURLToPath(import.meta.url));
// Find the workspace tools/ dir by walking up (clone depth varies).
function findUp(rel) {
  let d = here;
  for (let i = 0; i < 8; i++) {
    const c = path.join(d, rel);
    if (fs.existsSync(c)) return c;
    d = path.dirname(d);
  }
  throw new Error(`not found walking up from ${here}: ${rel}`);
}
const toolsDir = process.env.AION_TOOLS_DIR ||
  path.dirname(findUp('tools/threejs/node_modules/puppeteer-core'));
const puppeteer = (await import(pathToFileURL(path.join(toolsDir,
  'threejs/node_modules/puppeteer-core/lib/esm/puppeteer/puppeteer-core.js')))).default;
const out = process.argv[2] ||
  path.join(path.dirname(toolsDir), 'your_files/aion-env-luci-effetti-sheet.png');
const chrome = process.env.CHROME_HEADLESS_SHELL || path.join(toolsDir,
  'browsers/chrome-headless-shell/linux-159.0.8154.112/chrome-headless-shell-linux64/chrome-headless-shell');

const t0 = Date.now();
const browser = await puppeteer.launch({ executablePath: chrome, headless: true,
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--allow-file-access-from-files'] });
const page = await browser.newPage();
await page.setViewport({ width: 1640, height: 1200, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('PAGEERROR', e.message));
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.error('CONSOLE', m.text()); });
await page.goto(`file://${path.join(here, 'proof.html')}`, { waitUntil: 'load', timeout: 120000 });
await page.waitForFunction(() => window.__done === true, { timeout: 120000 });
const timings = await page.evaluate(() => window.__timings);
const qa = await page.evaluate(() => window.__qa);
await page.screenshot({ path: out, fullPage: true });
await browser.close();
console.log(JSON.stringify({ out, totalMs: Date.now() - t0, cellMs: timings,
  compositionQA: Object.fromEntries(Object.entries(qa).map(([k, v]) => [k, v.score])) }, null, 1));
