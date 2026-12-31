import puppeteer from '/home/hatch/workspace/tools/threejs/node_modules/puppeteer-core/lib/esm/puppeteer/puppeteer-core.js';
import fs from 'node:fs';
const fps=parseFloat(process.env.FPS||'24'), dur=parseFloat(process.env.DUR||'18');
const START=parseInt(process.env.START||'0'), END=parseInt(process.env.END||'99999');
const frames=Math.round(fps*dur);
const out=process.env.OUT||'/home/hatch/workspace/aion-3d-powerup/frames';
fs.mkdirSync(out,{recursive:true});
const t0=Date.now();
const browser=await puppeteer.launch({executablePath:process.env.CHROME_HEADLESS_SHELL||'/home/hatch/workspace/tools/browsers/chrome-headless-shell/linux-159.0.8154.112/chrome-headless-shell-linux64/chrome-headless-shell',headless:true,
 args:['--no-sandbox','--use-gl=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--allow-file-access-from-files']});
const page=await browser.newPage();
await page.setViewport({width:540,height:960,deviceScaleFactor:1});
page.on('console',m=>console.log('CONSOLE',m.type(),m.text()));page.on('pageerror',e=>console.error('PAGEERR',e.message));
await page.goto('file://'+new URL('./scene.html',import.meta.url).pathname);
await page.waitForFunction(()=>window.__ready===true,{timeout:30000});
const gl=await page.evaluate(()=>{const c=document.createElement('canvas');
 const g=c.getContext('webgl2');return g?g.getParameter(g.VERSION):'no-webgl2';});
console.log('WebGL:',gl,'frames:',frames);
for(let f=START;f<Math.min(frames,END);f++){
 await page.evaluate(t=>window.renderFrame(t),f/fps);
 await page.screenshot({path:`${out}/f${String(f).padStart(4,'0')}.jpg`,type:'jpeg',quality:92});
 if(f%60===0)console.log(f,'/',frames,((Date.now()-t0)/1000).toFixed(1)+'s');
}
await browser.close();
console.log('DONE',frames,'frames in',((Date.now()-t0)/1000).toFixed(1),'s');
