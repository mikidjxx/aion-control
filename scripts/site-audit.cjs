// Full accessibility check of public pages in a real browser. It opens pages and submits nothing.
// Usage: AXE=/path/to/axe.min.js node scripts/site-audit.cjs result.json https://site/ https://site/page
// Needs playwright and axe-core 4 installed outside this repository. Run it only on sites whose owner agreed.
const {chromium}=require("playwright"),fs=require("node:fs");
const axe=fs.readFileSync(process.env.AXE,"utf8"),[out,...urls]=process.argv.slice(2);
(async()=>{
 const browser=await chromium.launch(),pages=[];
 for(const url of urls){
  const p={url};
  const context=await browser.newContext({viewport:{width:1280,height:900},deviceScaleFactor:2,locale:"it-IT",bypassCSP:true}),tab=await context.newPage();
  try{
   const answer=await tab.goto(url,{waitUntil:"load",timeout:30000});await tab.waitForTimeout(1500);
   p.status=answer?.status();if(!answer?.ok())throw Error("HTTP "+p.status);p.title=await tab.title();
   p.shot=out.replace(/\.json$/,"")+"-"+(pages.length+1)+".png";await tab.screenshot({path:p.shot});
   p.axe=await tab.evaluate(axe+`;axe.run(document,{runOnly:["wcag2a","wcag2aa","wcag21a","wcag21aa"]}).then(r=>({version:r.testEngine.version,
    violations:r.violations.map(v=>({id:v.id,impact:v.impact,count:v.nodes.length,samples:v.nodes.slice(0,3).map(n=>n.html.slice(0,160)),why:v.nodes[0].failureSummary})),
    review:r.incomplete.map(v=>({id:v.id,count:v.nodes.length}))}))`);
   // Clickable elements the keyboard cannot reach. Only inline handlers are visible from outside.
   p.mouseOnly=await tab.evaluate(()=>[...document.querySelectorAll("[onclick]")].filter(e=>e.tabIndex<0&&e.getClientRects().length).map(e=>e.outerHTML.slice(0,160)));
   // Walk with Tab and compare each control with its look when it has no focus.
   const look=()=>tab.evaluate(()=>{const e=document.activeElement;if(!e||e===document.body||e.dataset.auditSeen)return null;const read=()=>{const s=getComputedStyle(e);return [s.outlineStyle==="none"?0:s.outlineWidth,s.outlineColor,s.boxShadow,s.borderColor,s.backgroundColor,s.textDecorationLine].join("|")};const on=read();e.dataset.auditSeen="1";e.blur();const off=read();e.focus();return {html:e.outerHTML.replace(/ data-audit-seen="1"/,"").slice(0,120),visible:on!==off}});
   p.keyboard=[];for(let i=0;i<80;i++){await tab.keyboard.press("Tab");const at=await look();if(!at)break;p.keyboard.push(at)}
   await tab.setViewportSize({width:320,height:640});await tab.waitForTimeout(400);
   p.width320=await tab.evaluate(()=>document.documentElement.scrollWidth);
  }catch(e){p.error=String(e.message).slice(0,200)}
  await context.close();pages.push(p);
 }
 await browser.close();fs.writeFileSync(out,JSON.stringify({checkedAt:new Date().toISOString(),pages},null,1));
 for(const p of pages)console.log(p.url,p.error??JSON.stringify({violations:p.axe.violations.map(v=>v.id+":"+v.count),review:p.axe.review,mouseOnly:p.mouseOnly.length,controls:p.keyboard.length,noFocus:p.keyboard.filter(k=>!k.visible).length,width320:p.width320}));
})();
