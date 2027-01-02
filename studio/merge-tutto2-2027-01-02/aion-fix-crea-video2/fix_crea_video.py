#!/usr/bin/env python3
"""Fix Crea video (FixCreaVideo2): tasti morti + interfaccia, patch idempotente su public/index.html.
Uso: python3 fix_crea_video.py public/index.html [--check]
Zero spend, nessuna chiamata di rete. Ogni sostituzione è verificata: se un ancoraggio
manca (codice cambiato) lo script si ferma senza scrivere, niente patch a metà."""
import pathlib, sys

CSS = """
/* FixCreaVideo2: Crea video leggibile e toccabile (mobile prima) */
#describe-form textarea{font-size:16px;line-height:1.5;min-height:118px;border-radius:14px}
#describe-form select,#engine-form input,#engine-form select,#engine-form textarea{font-size:16px;min-height:48px;border-radius:12px;width:100%}
#describe-form .plan-chip,#describe-form button,#engine-form button{min-height:48px}
#describe-form .chip-row{gap:8px;flex-wrap:wrap}
#describe-form button[disabled],#engine-form button[disabled]{opacity:.55;cursor:wait}
#describe-count{font-variant-numeric:tabular-nums}
.d7-grid2{align-items:start}
@media(max-width:760px){.d7-grid2{grid-template-columns:1fr!important}.describe-opts{grid-template-columns:1fr!important}
 #describe-form .cta-wide{position:sticky;bottom:10px;z-index:3;width:100%;box-shadow:0 10px 28px rgba(0,0,0,.35)}}
"""

EDITS = [
 # 1. Refresh non deve rubare focus/cursore mentre scrivi in un INPUT (titolo ecc.)
 ("const writing=()=>['TEXTAREA','SELECT'].includes(document.activeElement?.tagName)||!!document.activeElement?.dataset?.wish",
  "const writing=()=>['TEXTAREA','SELECT','INPUT'].includes(document.activeElement?.tagName)||!!document.activeElement?.dataset?.wish"),
 # 2. Contatore caratteri con id (prima era statico: scrivevi e restava fermo)
 ("+'<p style=\"text-align:right\"><small>'+describeState.text.length+' / 500</small></p>'",
  "+'<p style=\"text-align:right\"><small id=\"describe-count\">'+describeState.text.length+' / 500</small></p>'"),
 # 3. Select Stile: valore selezionato persiste dopo re-render (prima si azzerava)
 ("<label>Stile<select id=\"describe-style\"><option value=\"\">3D cartoon / 2.5D</option><option value=\"benchmark\">Benchmark film-3D</option><option value=\"level2\">Livello 2 cel shading</option></select></label>",
  "<label>Stile<select id=\"describe-style\"><option value=\"\">3D cartoon / 2.5D</option><option value=\"benchmark\"'+(describeState.overrides.style==='benchmark'?' selected':'')+'>Benchmark film-3D</option><option value=\"level2\"'+(describeState.overrides.style==='level2'?' selected':'')+'>Livello 2 cel shading</option></select></label>"),
 # 4. Pulsante principale: feedback mentre lavora
 ("+'<button class=\"primary cta-wide\" type=\"submit\"'+(describeState.busy?' disabled':'')+'>'+icon('spark')+' Capisci e prepara il video '+icon('next')+'</button></form>')",
  "+'<button class=\"primary cta-wide\" type=\"submit\" aria-busy=\"'+!!describeState.busy+'\"'+(describeState.busy?' disabled':'')+'>'+icon('spark')+(describeState.busy?' Sto capendo la tua idea…':' Capisci e prepara il video ')+icon('next')+'</button></form>')"),
 # 5. Campo choice: value esplicito; lines: default non-array non deve far crashare la pagina
 ("p.options.map(o=>'<option'+(o===p.default?' selected':'')+'>'+E(o)+'</option>')",
  "p.options.map(o=>'<option value=\"'+E(o)+'\"'+(o===p.default?' selected':'')+'>'+E(o)+'</option>')"),
 ("E(p.default.join('\\n'))",
  "E(Array.isArray(p.default)?p.default.join('\\n'):(p.default??''))"),
 # 6. describePreviewCall: niente doppie chiamate mentre è occupato; ricorda testo del piano
 ("async function describePreviewCall(extra={}){\n const text=($('describe-text')?.value??describeState.text).trim()",
  "async function describePreviewCall(extra={}){\n if(describeState.busy)return\n const text=($('describe-text')?.value??describeState.text).trim()"),
 ("  describeState.plan=out.plan",
  "  describeState.plan=out.plan;describeState.planText=text"),
 # 7. Engine form: disabilita+feedback, valida numeri, riabilita su errore (prima: doppio click = doppio job, zero feedback)
 (" if(eng){eng.onsubmit=async e=>{e.preventDefault();const f=new FormData(eng),body={}\n"
  "   for(const p of cp.engine.parameters)body[p.id]=p.type==='number'?Number(f.get(p.id)):f.get(p.id)\n"
  "   try{const job=await controlPost('engine-25d',body);notice('Job '+job.id+' in coda per il motore 2.5D.');cpAt=0;await controlData(true);render()}\n"
  "   catch(x){notice('Job non accodato: '+x.message)}}",
  " if(eng){eng.onsubmit=async e=>{e.preventDefault();const btn=eng.querySelector('button[type=submit]');if(btn?.disabled)return\n"
  "   const f=new FormData(eng),body={}\n"
  "   for(const p of cp.engine.parameters){body[p.id]=p.type==='number'?Number(f.get(p.id)):f.get(p.id);"
  "if(p.type==='number'&&!Number.isFinite(body[p.id])){notice('Controlla «'+p.label+'»: serve un numero.');return}}\n"
  "   const label=btn?btn.innerHTML:'';if(btn){btn.disabled=true;btn.textContent='Accodamento…'}\n"
  "   try{const job=await controlPost('engine-25d',body);notice('Job '+job.id+' in coda per il motore 2.5D.');cpAt=0;await controlData(true);render()}\n"
  "   catch(x){notice('Job non accodato: '+x.message);if(btn){btn.disabled=false;btn.innerHTML=label}}}"),
 # 8. Mood preview: classe iniziale dal select, non solo al cambio
 ("const mood=eng.querySelector('[name=mood]');if(mood)mood.onchange=()=>{const prev=$('engine-preview');if(prev)prev.className='engine-preview '+mood.value}",
  "const mood=eng.querySelector('[name=mood]');if(mood){const syncMood=()=>{const prev=$('engine-preview');if(prev)prev.className='engine-preview '+mood.value};mood.onchange=syncMood;syncMood()}"),
 # 9. Contatore live + select salvate subito (durata/formato/stile)
 ("  if(dtext)dtext.oninput=()=>{describeState.text=dtext.value}",
  "  if(dtext)dtext.oninput=()=>{describeState.text=dtext.value;const c=$('describe-count');if(c)c.textContent=dtext.value.length+' / 500'}\n"
  "  for(const [id,key] of [['describe-duration','duration'],['describe-format','format'],['describe-style','style']]){const el=$(id);"
  "if(el)el.onchange=()=>{if(el.value)describeState.overrides={...describeState.overrides,[key]:key==='duration'?Number(el.value):el.value};"
  "else{const o={...describeState.overrides};delete o[key];describeState.overrides=o}}}"),
 # 10. Submit descrizione: legge anche Stile e NON azzera chip vince/mood già scelti
 ("   const dur=$('describe-duration')?.value,fmt=$('describe-format')?.value\n"
  "   describeState.overrides={...(dur?{duration:Number(dur)}:{}),...(fmt?{format:fmt}:{})}",
  "   const dur=$('describe-duration')?.value,fmt=$('describe-format')?.value,sty=$('describe-style')?.value\n"
  "   describeState.overrides={...describeState.overrides,...(dur?{duration:Number(dur)}:{}),...(fmt?{format:fmt}:{}),...(sty?{style:sty}:{})}"),
 # 11. Coda: se hai cambiato testo dopo il piano, prima ricapisco (niente job diverso dal piano visto)
 ("  if(dq)dq.onclick=async()=>{describeState.busy=true;render()",
  "  if(dq)dq.onclick=async()=>{if(describeState.busy)return;"
  "const cur=($('describe-text')?.value??describeState.text).trim();"
  "if(describeState.planText&&cur!==describeState.planText){notice('Hai cambiato la descrizione: ricontrollo il piano prima di accodare.');await describePreviewCall();return}"
  "describeState.busy=true;render()"),
 # 12. Retry job: feedback e niente doppio click
 (" document.querySelectorAll('[data-retry-job]').forEach(b=>b.onclick=async()=>{\n"
  "  try{const out=await controlPost('engine-25d',{action:'retry',id:Number(b.dataset.retryJob)})",
  " document.querySelectorAll('[data-retry-job]').forEach(b=>b.onclick=async()=>{if(b.disabled)return;b.disabled=true;b.textContent='Rimetto in coda…'\n"
  "  try{const out=await controlPost('engine-25d',{action:'retry',id:Number(b.dataset.retryJob)})"),
 ("  catch(x){notice('Riprova non riuscita: '+x.message)}})",
  "  catch(x){notice('Riprova non riuscita: '+x.message);b.disabled=false;b.textContent='Riprova'}})"),
]

def apply(src: str) -> tuple[str, list[str]]:
    done, missing = [], []
    for old, new in EDITS:
        if new in src:
            done.append("gia-presente: " + old[:48]); continue
        if old not in src:
            missing.append(old[:90]); continue
        src = src.replace(old, new, 1); done.append("ok: " + old[:48])
    if "FixCreaVideo2: Crea video leggibile" not in src:
        anchor = "</style>"
        if anchor in src:
            src = src.replace(anchor, CSS + anchor, 1); done.append("ok: CSS")
        else:
            missing.append("</style>")
    else:
        done.append("gia-presente: CSS")
    return src, done, missing

if __name__ == "__main__":
    path = pathlib.Path(sys.argv[1]); check = "--check" in sys.argv
    src = path.read_text(encoding="utf-8", errors="ignore")
    out, done, missing = apply(src)
    for d in done: print(d)
    if missing:
        print("ANCORAGGI MANCANTI (nessuna scrittura):"); [print(" -", m) for m in missing]; sys.exit(2)
    if check:
        print("check ok, nessuna scrittura"); sys.exit(0)
    if out != src:
        path.write_text(out, encoding="utf-8"); print("patch applicata:", path, len(src), "->", len(out))
    else:
        print("gia patchato, nessuna modifica")
