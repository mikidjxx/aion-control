#!/usr/bin/env python3
"""FixCreaVideo3: patch deterministica sezione Crea video di public/index.html.
Uso: python3 build-fix.py <index.html sorgente> <index.html uscita>
Ogni sostituzione deve combaciare esattamente una volta, altrimenti abortisce.
"""
import sys

src = open(sys.argv[1], encoding="utf-8").read()
out = src
applied = []

def rep(name, old, new, count=1):
    global out
    n = out.count(old)
    assert n == count, f"{name}: attese {count} occorrenze, trovate {n}"
    out = out.replace(old, new)
    applied.append(name)

# 1) Contatore caratteri con id (aggiornabile live) + textarea accessibile
rep("contatore-live",
    """+'<p style="text-align:right"><small>'+describeState.text.length+' / 500</small></p>'""",
    """+'<p style="text-align:right"><small id="describe-count" aria-live="polite">'+describeState.text.length+' / 500</small></p>'""")

# 2) Select stile: stato selezionato preservato (prima si resettava sempre)
rep("stile-selezionato",
    """+'<label>Stile<select id="describe-style"><option value="">3D cartoon / 2.5D</option><option value="benchmark">Benchmark film-3D</option><option value="level2">Livello 2 cel shading</option></select></label></div>'""",
    """+'<label>Stile<select id="describe-style">'+[['','3D cartoon / 2.5D'],['benchmark','Benchmark film-3D'],['level2','Livello 2 cel shading']].map(([v,l])=>'<option value="'+v+'"'+(describeState.overrides.style===v?' selected':'')+'>'+l+'</option>').join('')+'</select></label></div>'""")

# 3) Pulsante principale: feedback busy visibile, non solo disabled muto
rep("cta-busy",
    """+'<button class="primary cta-wide" type="submit"'+(describeState.busy?' disabled':'')+'>'+icon('spark')+' Capisci e prepara il video '+icon('next')+'</button></form>')""",
    """+'<button class="primary cta-wide" id="describe-submit" type="submit"'+(describeState.busy?' disabled aria-busy="true"':'')+'>'+icon('spark')+' '+(describeState.busy?'Capisco la tua idea…':'Capisci e prepara il video')+' '+icon('next')+'</button></form>')""")

# 4) Pulsante coda: feedback accodamento
rep("coda-busy",
    """+'<p class="space"><button type="button" class="primary" id="describe-queue"'+(describeState.busy?' disabled':'')+'>✓ Va bene così · metti in coda</button></p>'""",
    """+'<p class="space"><button type="button" class="primary cta-wide" id="describe-queue"'+(describeState.busy?' disabled aria-busy="true"':'')+'>'+(describeState.busy?'Accodamento…':'✓ Va bene così · metti in coda')+'</button></p>'""")

# 5) describePreviewCall: testo esplicito (fix chip esempi), guard busy, focus se vuoto, finally
rep("preview-call",
    """async function describePreviewCall(extra={}){
 const text=($('describe-text')?.value??describeState.text).trim()
 if(!text){notice('Scrivi prima una descrizione, anche corta: per esempio «gara nel vulcano, vince il criceto».');return}
 describeState.text=text;describeState.busy=true;render()
 try{
  const out=await controlPost('engine-25d',{action:extra.ai?'describe-ai':'describe',
   description:text,overrides:{...describeState.overrides,...(extra.overrides||{})}})
  describeState.plan=out.plan
  describeState.aiNote=out.ai?(out.ai.used?'Scene arricchite con IA gratuita (combo manuale).':out.ai.reason):''
  notice(out.hint||'Ecco cosa ho capito.')
 }catch(x){notice('Non sono riuscito a capire la descrizione: '+x.message+'. Riprova con parole più semplici.')}
 describeState.busy=false;render()
}""",
    """async function describePreviewCall(extra={}){
 if(describeState.busy)return
 const text=String(extra.text??$('describe-text')?.value??describeState.text).trim()
 if(!text){notice('Scrivi prima una descrizione, anche corta: per esempio «gara nel vulcano, vince il criceto».');$('describe-text')?.focus();return}
 describeState.text=text;describeState.busy=true;render()
 try{
  const out=await controlPost('engine-25d',{action:extra.ai?'describe-ai':'describe',
   description:text,overrides:{...describeState.overrides,...(extra.overrides||{})}})
  describeState.plan=out.plan
  describeState.aiNote=out.ai?(out.ai.used?'Scene arricchite con IA gratuita (combo manuale).':out.ai.reason):''
  notice(out.hint||'Ecco cosa ho capito.')
 }catch(x){notice('Non sono riuscito a capire la descrizione: '+x.message+'. Riprova con parole più semplici.')}
 finally{describeState.busy=false;render()}
}""")

# 6) Handler form: leggi anche lo stile; contatore live; chip esempi passano il testo
rep("handler-form",
    """ const dform=$('describe-form')
 if(dform){
  const dtext=$('describe-text')
  if(dtext)dtext.oninput=()=>{describeState.text=dtext.value}
  dform.onsubmit=async e=>{e.preventDefault()
   const dur=$('describe-duration')?.value,fmt=$('describe-format')?.value
   describeState.overrides={...(dur?{duration:Number(dur)}:{}),...(fmt?{format:fmt}:{})}
   await describePreviewCall()}
  document.querySelectorAll('[data-describe-example]').forEach(b=>b.onclick=async()=>{
   describeState.text=(cp.engine.describe?.examples||[])[Number(b.dataset.describeExample)]||''
   describeState.overrides={};await describePreviewCall()})""",
    """ const dform=$('describe-form')
 if(dform){
  const dtext=$('describe-text')
  if(dtext)dtext.oninput=()=>{describeState.text=dtext.value;const c=$('describe-count');if(c)c.textContent=dtext.value.length+' / 500'}
  dform.onsubmit=async e=>{e.preventDefault()
   const dur=$('describe-duration')?.value,fmt=$('describe-format')?.value,sty=$('describe-style')?.value
   describeState.overrides={...(dur?{duration:Number(dur)}:{}),...(fmt?{format:fmt}:{}),...(sty?{style:sty}:{})}
   await describePreviewCall()}
  document.querySelectorAll('[data-describe-example]').forEach(b=>b.onclick=async()=>{
   const ex=(cp?.engine?.describe?.examples||[])[Number(b.dataset.describeExample)]||''
   if(!ex){notice('Esempio non disponibile: scrivi tu una frase corta.');return}
   describeState.overrides={};await describePreviewCall({text:ex})})""")

# 7) Chip piano / domanda / coda / IA: fuori dal guard del form, feedback immediato
rep("handler-chip-coda",
    """  document.querySelectorAll('[data-plan-chip]').forEach(b=>b.onclick=async()=>{
   const [kind,value]=b.dataset.planChip.split(':')
   describeState.overrides={...describeState.overrides,
    [kind]:kind==='duration'?Number(value):value}
   await describePreviewCall()})
  document.querySelectorAll('[data-plan-question]').forEach(b=>b.onclick=async()=>{
   const opt=describeState.plan?.question?.options?.[Number(b.dataset.planQuestion)]
   if(opt)await describePreviewCall({overrides:opt.overrides})})
  const dq=$('describe-queue')
  if(dq)dq.onclick=async()=>{describeState.busy=true;render()
   try{const job=await controlPost('engine-25d',{action:'describe-queue',
     description:describeState.text,overrides:describeState.overrides})
    notice(job.hint||('Job '+job.id+' in coda.'));describeState.plan=job.plan||describeState.plan
    cpAt=0;await controlData(true)}
   catch(x){notice('Job non accodato: '+x.message)}
   describeState.busy=false;render()}
  const dai=$('describe-ai')
  if(dai)dai.onclick=async()=>{await describePreviewCall({ai:true})}
 }""",
    """ }
 document.querySelectorAll('[data-plan-chip]').forEach(b=>b.onclick=async()=>{
  if(describeState.busy)return
  const [kind,value]=b.dataset.planChip.split(':')
  describeState.overrides={...describeState.overrides,
   [kind]:kind==='duration'?Number(value):value}
  await describePreviewCall()})
 document.querySelectorAll('[data-plan-question]').forEach(b=>b.onclick=async()=>{
  const opt=describeState.plan?.question?.options?.[Number(b.dataset.planQuestion)]
  if(opt)await describePreviewCall({overrides:opt.overrides})})
 const dq=$('describe-queue')
 if(dq)dq.onclick=async()=>{if(describeState.busy)return;describeState.busy=true;render()
  try{const job=await controlPost('engine-25d',{action:'describe-queue',
    description:describeState.text,overrides:describeState.overrides})
   notice(job.hint||('Job '+job.id+' in coda. Lo vedi qui sotto in «Video richiesti al motore».'));describeState.plan=job.plan||describeState.plan
   cpAt=0;await controlData(true)}
  catch(x){notice('Job non accodato: '+x.message)}
  finally{describeState.busy=false;render()}}
 const dai=$('describe-ai')
 if(dai)dai.onclick=async()=>{await describePreviewCall({ai:true})}""")

# 8) Form manuale motore: feedback + guard dati/NaN
rep("handler-engine-form",
    """ const eng=$('engine-form')
 if(eng){eng.onsubmit=async e=>{e.preventDefault();const f=new FormData(eng),body={}
   for(const p of cp.engine.parameters)body[p.id]=p.type==='number'?Number(f.get(p.id)):f.get(p.id)
   try{const job=await controlPost('engine-25d',body);notice('Job '+job.id+' in coda per il motore 2.5D.');cpAt=0;await controlData(true);render()}
   catch(x){notice('Job non accodato: '+x.message)}}""",
    """ const eng=$('engine-form')
 if(eng){eng.onsubmit=async e=>{e.preventDefault()
   const btn=eng.querySelector('button[type=submit]');if(btn?.disabled)return
   if(!cp?.engine?.parameters){notice('Dati motore non ancora pronti: aspetta un secondo e riprova.');return}
   const f=new FormData(eng),body={}
   for(const p of cp.engine.parameters){const v=f.get(p.id);body[p.id]=p.type==='number'?(Number.isFinite(Number(v))?Number(v):p.default):v}
   if(btn){btn.disabled=true;btn.setAttribute('aria-busy','true');btn.textContent='Accodamento…'}
   try{const job=await controlPost('engine-25d',body);notice('Job '+job.id+' in coda per il motore 2.5D.');cpAt=0;await controlData(true);render()}
   catch(x){notice('Job non accodato: '+x.message);if(btn){btn.disabled=false;btn.removeAttribute('aria-busy');btn.textContent='Crea il video · metti in coda'}}}""")

# 9) Retry job: feedback immediato anti doppio click
rep("handler-retry",
    """ document.querySelectorAll('[data-retry-job]').forEach(b=>b.onclick=async()=>{
  try{const out=await controlPost('engine-25d',{action:'retry',id:Number(b.dataset.retryJob)})""",
    """ document.querySelectorAll('[data-retry-job]').forEach(b=>b.onclick=async()=>{
  if(b.disabled)return;b.disabled=true;b.setAttribute('aria-busy','true');b.textContent='Rimetto in coda…'
  try{const out=await controlPost('engine-25d',{action:'retry',id:Number(b.dataset.retryJob)})""")

# 10) Focus preservato sulla textarea descrizione ai re-render (refresh 30s)
rep("focus-describe",
    """ if(field==='q'&&$('q')){$('q').focus({preventScroll:true});$('q').setSelectionRange(pos,pos)}""",
    """ if(field==='q'&&$('q')){$('q').focus({preventScroll:true});$('q').setSelectionRange(pos,pos)}
 if(field==='describe-text'&&$('describe-text')){const t=$('describe-text');t.focus({preventScroll:true});if(pos!=null)t.setSelectionRange(pos,pos)}""")

# 11) CSS: bella e toccabile su mobile, CTA evidente, disabled leggibile
rep("css-crea-video",
    "</style>",
    """/* FixCreaVideo3: Crea video bella e toccabile */
#describe-text{width:100%;min-height:132px;font-size:17px;line-height:1.45;border-radius:16px;padding:16px;resize:vertical}
.describe-opts select,.form-grid select,.form-grid input,.form-grid textarea{min-height:50px;font-size:16px;border-radius:12px;padding:10px 12px;width:100%}
.cta-wide{background:linear-gradient(90deg,#ffd23f,#ffb84d);color:#241a05;border:0;font-weight:900;box-shadow:0 10px 26px #ffb84d33;cursor:pointer}
.cta-wide:hover{filter:brightness(1.05)}
.cta-wide:disabled,.plan-chip:disabled,button:disabled{opacity:.55;cursor:wait}
.plan-card{border:1px solid #4a3d8f;border-radius:16px;padding:18px;margin-top:16px;background:linear-gradient(160deg,#1d1838,#141126)}
.plan-chip{cursor:pointer;transition:border-color .15s,background .15s}
.plan-chip:hover{border-color:#7c5cff}
.plan-chip.example{font-size:15px}
.d7-foot{flex-wrap:wrap}
@media(max-width:640px){.chip-row.examples{grid-template-columns:1fr}.d7-scenes{grid-template-columns:repeat(3,1fr);gap:8px}.d7-scene p{font-size:12px}.cta-wide{min-height:62px;font-size:17px}}
</style>""")

open(sys.argv[2], "w", encoding="utf-8").write(out)
print("patch applicate:", len(applied), applied)
print("byte prima/dopo:", len(src.encode()), len(out.encode()))
