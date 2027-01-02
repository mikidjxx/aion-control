#!/usr/bin/env python3
"""FixCreaVideo1: patch riproducibile per public/index.html (base post-PR #485).

Uso: python3 build-fix.py public/index.html
Corregge la pagina 1 Crea video: tasti esempio/stile morti, nessun feedback
busy, doppi invii, crash su job/params malformati, polish visivo scoped.
Nessun merge: staging per il prossimo merge raggruppato con ok di Mirko.
"""
import pathlib, sys

p = pathlib.Path(sys.argv[1]); s = p.read_text()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c >= n, (a[:90], c)
    s = s.replace(a, b, n)

# ---------- 1. CSS polish scoped Crea video (in coda, vince sulle regole vecchie)
rep('</style>', """
/* FixCreaVideo1: pagina Crea video leggibile, tasti con feedback vero */
.d7-grid2{align-items:start}
#describe-text{width:100%;box-sizing:border-box;padding:16px;line-height:1.45;resize:vertical}
#describe-text:focus{outline:3px solid #ffd23f;outline-offset:2px;border-color:#ffd23f}
.describe-count{text-align:right;margin:6px 0 0;color:var(--muted)}
.describe-opts select{width:100%;min-height:52px;font-size:16px;border-radius:12px;padding:10px 12px}
.plan-chip{cursor:pointer;transition:transform .12s ease,border-color .12s ease,background .12s ease}
.plan-chip:hover:not(:disabled){border-color:#ffd23f;transform:translateY(-1px)}
.plan-chip:active:not(:disabled){transform:translateY(1px)}
.plan-chip:focus-visible,button:focus-visible,a:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #ffd23f;outline-offset:2px}
button:disabled{opacity:.55;cursor:wait}
.cta-wide{box-shadow:0 10px 28px #7c5cff55}
.cta-wide:not(:disabled):hover{filter:brightness(1.08)}
.plan-card{margin-top:16px;padding:16px;border:1px solid var(--border);border-radius:16px;background:#12101f}
.plan-beats{padding-left:22px;line-height:1.55}
#describe-queue,#describe-ai{min-height:52px;border-radius:12px}
#engine-form button[type=submit]{min-height:56px;border-radius:14px;font-size:17px}
#engine-form summary{min-height:48px;display:flex;align-items:center;cursor:pointer}
@media(max-width:800px){.d7-scenes{grid-template-columns:1fr}.cta-wide,#describe-queue,#engine-form button[type=submit]{width:100%}.plan-chip{width:100%}}
</style>""")

# ---------- 2. Contatore caratteri vivo + stile persistito nel select
rep("""+'<p style="text-align:right"><small>'+describeState.text.length+' / 500</small></p>'""",
    """+'<p class="describe-count"><small id="describe-count">'+describeState.text.length+' / 500</small></p>'""")
rep("""<label>Stile<select id="describe-style"><option value="">3D cartoon / 2.5D</option><option value="benchmark">Benchmark film-3D</option><option value="level2">Livello 2 cel shading</option></select></label>""",
    """<label>Stile<select id="describe-style"><option value="">3D cartoon / 2.5D</option><option value="benchmark"'+(describeState.overrides.style==='benchmark'?' selected':'')+'>Benchmark film-3D</option><option value="level2"'+(describeState.overrides.style==='level2'?' selected':'')+'>Livello 2 cel shading</option></select></label>""")

# ---------- 3. Esempi fallback: mai pagina senza idee toccabili
rep(" const examples=cp.engine.describe?.examples||[]",
    " const examples=(cp.engine?.describe?.examples?.length?cp.engine.describe.examples:['Gara nel vulcano, vince il criceto al fotofinish','Aion contro il gorilla gigante nell\\'arena vulcano','Criceto astronauta su un pianeta assurdo, twist finale'])")

# ---------- 4. Pulsante principale: label busy vera
rep("""+'<button class="primary cta-wide" type="submit"'+(describeState.busy?' disabled':'')+'>'+icon('spark')+' Capisci e prepara il video '+icon('next')+'</button></form>')""",
    """+'<button class="primary cta-wide" type="submit"'+(describeState.busy?' disabled aria-busy="true"':'')+'>'+icon('spark')+(describeState.busy?' Sto preparando il piano…':' Capisci e prepara il video ')+icon('next')+'</button></form>')""")

# ---------- 5. Chip/queue/ai disabilitati mentre busy (niente doppi click)
rep("""const chip=(kind,value,label,on)=>editable?'<button type="button" class="plan-chip'+(on?' on':'')+'" data-plan-chip="'+kind+':'+value+'" aria-pressed="'+!!on+'">'+E(label)+'</button>':''""",
    """const chip=(kind,value,label,on)=>editable?'<button type="button" class="plan-chip'+(on?' on':'')+'" data-plan-chip="'+kind+':'+value+'" aria-pressed="'+!!on+'"'+(describeState.busy?' disabled':'')+'>'+E(label)+'</button>':''""")
rep("""+'<p class="space"><button type="button" class="primary" id="describe-queue"'+(describeState.busy?' disabled':'')+'>✓ Va bene così · metti in coda</button></p>'""",
    """+'<p class="space"><button type="button" class="primary" id="describe-queue"'+(describeState.busy?' disabled aria-busy="true"':'')+'>'+(describeState.busy?'Accodamento…':'✓ Va bene così · metti in coda')+'</button></p>'""")
rep("""<button type="button" id="describe-ai">Arricchisci con IA gratuita (manuale, se attiva)</button>""",
    """<button type="button" id="describe-ai"'+(describeState.busy?' disabled':'')+'>Arricchisci con IA gratuita (manuale, se attiva)</button>""")

# ---------- 6. describePreviewCall: testo esplicito vince sul textarea vecchio
rep(" const text=($('describe-text')?.value??describeState.text).trim()",
    " const text=String(extra.text??$('describe-text')?.value??describeState.text??'').trim()")
rep(" describeState.text=text;describeState.busy=true;render()",
    " if(describeState.busy)return\n describeState.text=text;describeState.busy=true;render()")

# ---------- 7. Bind describe: contatore, stile letto, esempio riempie il textarea
rep("  if(dtext)dtext.oninput=()=>{describeState.text=dtext.value}",
    "  if(dtext)dtext.oninput=()=>{describeState.text=dtext.value;const c=$('describe-count');if(c)c.textContent=dtext.value.length+' / 500'}")
rep("""   const dur=$('describe-duration')?.value,fmt=$('describe-format')?.value
   describeState.overrides={...(dur?{duration:Number(dur)}:{}),...(fmt?{format:fmt}:{})}""",
    """   const dur=$('describe-duration')?.value,fmt=$('describe-format')?.value,sty=$('describe-style')?.value
   describeState.overrides={...(dur?{duration:Number(dur)}:{}),...(fmt?{format:fmt}:{}),...(sty?{style:sty}:{})}""")
rep("""  document.querySelectorAll('[data-describe-example]').forEach(b=>b.onclick=async()=>{
   describeState.text=(cp.engine.describe?.examples||[])[Number(b.dataset.describeExample)]||''
   describeState.overrides={};await describePreviewCall()})""",
    """  document.querySelectorAll('[data-describe-example]').forEach(b=>b.onclick=async()=>{
   const ex=(cp.engine?.describe?.examples||[])[Number(b.dataset.describeExample)]||b.textContent.trim()
   describeState.text=ex;describeState.overrides={}
   const t=$('describe-text');if(t){t.value=ex;const c=$('describe-count');if(c)c.textContent=ex.length+' / 500'}
   await describePreviewCall({text:ex})})""")

# ---------- 8. Queue: guard piano/testo, niente doppio invio
rep("  if(dq)dq.onclick=async()=>{describeState.busy=true;render()",
    """  if(dq)dq.onclick=async()=>{if(describeState.busy)return
   if(!describeState.plan||!describeState.text.trim()){notice('Prima premi «Capisci e prepara il video»: poi metto in coda il piano.');return}
   describeState.busy=true;render()""")

# ---------- 9. Form manuale motore: feedback, anti-doppio, numeri sicuri
rep(""" if(eng){eng.onsubmit=async e=>{e.preventDefault();const f=new FormData(eng),body={}
   for(const p of cp.engine.parameters)body[p.id]=p.type==='number'?Number(f.get(p.id)):f.get(p.id)
   try{const job=await controlPost('engine-25d',body);notice('Job '+job.id+' in coda per il motore 2.5D.');cpAt=0;await controlData(true);render()}
   catch(x){notice('Job non accodato: '+x.message)}}""",
    """ if(eng){eng.onsubmit=async e=>{e.preventDefault();if(eng.dataset.busy)return;eng.dataset.busy='1'
   const btn=eng.querySelector('button[type=submit]'),label=btn?btn.innerHTML:''
   if(btn){btn.disabled=true;btn.textContent='Accodamento…'}
   const f=new FormData(eng),body={}
   for(const p of cp.engine?.parameters||[]){const v=f.get(p.id);body[p.id]=p.type==='number'?(Number.isFinite(Number(v))?Number(v):p.default):v}
   try{const job=await controlPost('engine-25d',body);notice('Job '+job.id+' in coda per il motore 2.5D.');cpAt=0;await controlData(true);render()}
   catch(x){notice('Job non accodato: '+x.message);delete eng.dataset.busy;if(btn){btn.disabled=false;btn.innerHTML=label}}}""")

# ---------- 10. Retry: feedback + anti-doppio
rep(""" document.querySelectorAll('[data-retry-job]').forEach(b=>b.onclick=async()=>{
  try{const out=await controlPost('engine-25d',{action:'retry',id:Number(b.dataset.retryJob)})""",
    """ document.querySelectorAll('[data-retry-job]').forEach(b=>b.onclick=async()=>{
  if(b.disabled)return;b.disabled=true;b.textContent='Rimetto in coda…'
  try{const out=await controlPost('engine-25d',{action:'retry',id:Number(b.dataset.retryJob)})""")
rep("  catch(x){notice('Riprova non riuscita: '+x.message)}})",
    "  catch(x){notice('Riprova non riuscita: '+x.message);b.disabled=false;b.textContent='Riprova'}})")

# ---------- 11. Crash-proof render Crea: params/job malformati non uccidono i tasti
rep("if(p.type==='lines')return '<label class=\"wide\">'+E(p.label)+'<textarea name=\"'+E(p.id)+'\" rows=\"4\">'+E(p.default.join('\\n'))+'</textarea></label>'",
    "if(p.type==='lines')return '<label class=\"wide\">'+E(p.label)+'<textarea name=\"'+E(p.id)+'\" rows=\"4\">'+E((Array.isArray(p.default)?p.default:[p.default??'']).join('\\n'))+'</textarea></label>'")
rep("const base=e.parameters.filter(p=>baseIds.includes(p.id)),advanced=e.parameters.filter(p=>!baseIds.includes(p.id))",
    "const params=Array.isArray(e?.parameters)?e.parameters:[]\n const base=params.filter(p=>baseIds.includes(p.id)),advanced=params.filter(p=>!baseIds.includes(p.id))")
rep("const jobs=cp.engineJobs.map(j=>'<div class=\"line\"><div class=\"grow\"><b>Video '+j.id+' · '+E(j.params.title)+'</b><small>'+E(stateLabel(j.state))+' · '+E(j.params.duration)+' s · '+E(j.params.mode)",
    "const jobs=(cp.engineJobs||[]).map(j=>'<div class=\"line\"><div class=\"grow\"><b>Video '+j.id+' · '+E(j.params?.title||'Senza titolo')+'</b><small>'+E(stateLabel(j.state))+' · '+E(j.params?.duration??'—')+' s · '+E(j.params?.mode||'motore')")

p.write_text(s)
print('patch Crea video OK', len(s))
