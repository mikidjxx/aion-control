// The same authenticated Worker token is supplied by the existing dashboard closure; never store it.
export function start(root,{request,session,refresh}){
 const initial=session(),valid=()=>session()===initial;
 let busy=false,closed=false,turns=[];
 root.innerHTML=`
 <style>
 #raptor{min-width:0}
 .raptor-head{display:flex;align-items:center;gap:18px;padding:20px;border:1px solid var(--border);background:linear-gradient(125deg,#203b43,#251b49 70%);border-radius:16px}
 .raptor-sprite{width:128px;height:128px;flex:none;border-radius:20px;background:#484c52 url('/raptor/raptor.jpg') 0 0/300% 200% no-repeat;border:2px solid #6fe3d6;box-shadow:0 10px 24px #08071866}
 .raptor-busy .raptor-sprite{animation:raptor-run 600ms steps(2) infinite}
 @keyframes raptor-run{from{background-position:0 0}to{background-position:100% 0}}
 .raptor-head h2{margin:0;font:700 27px/1.1 var(--display)}
 .raptor-head p{margin:6px 0;color:var(--ink)}
 .raptor-commands{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
 .raptor-log{min-height:180px;max-height:440px;overflow:auto;display:flex;flex-direction:column;gap:12px;padding:12px 3px}
 .raptor-bubble{padding:10px 14px;border:1px solid var(--border);border-radius:14px;max-width:min(92%,700px);white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55}
 .raptor-user{align-self:flex-end;background:#40355e}
 .raptor-answer{align-self:flex-start;background:#14383a;border-color:#427879}
 .raptor-bubble small{display:block;color:#c9c4db;white-space:normal;margin-bottom:4px;font-size:11px}
 .raptor-form{display:grid;gap:10px;margin-top:8px}
 .raptor-form textarea{width:100%;min-height:108px;resize:vertical;display:block}
 .raptor-consent{display:flex;gap:10px;align-items:flex-start;color:var(--muted);font-size:12px;line-height:1.45}
 .raptor-consent input{margin-top:3px;flex:none}
 .raptor-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
 .raptor-status{min-height:20px;color:var(--warn);font-size:12px;white-space:pre-wrap}
 .raptor-tools{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:10px;margin-top:12px}
 .raptor-tools a,.raptor-tools button{justify-content:center;text-align:center;min-height:42px}
 @media(max-width:600px){.raptor-head{padding:14px;gap:12px}.raptor-sprite{width:85px;height:85px}.raptor-head h2{font-size:22px}.raptor-log{max-height:360px}.raptor-actions button{flex-grow:1}}
 @media(prefers-reduced-motion:reduce){.raptor-busy .raptor-sprite{animation:none}}
 </style>
 <section class="panel">
  <div class="raptor-head"><div class="raptor-sprite" role="img" aria-label="Velociraptor di Primal Chase"></div><div><h2>Raptor · Regia AION</h2><p>Il tuo assistente creativo e operativo.</p><small>Memoria privata · Motori gratuiti con protezione quote</small></div></div>
  <div class="raptor-commands"><button type="button" data-command="/stato">Stato Studio</button><button type="button" data-command="/motori">Motori IA</button><button type="button" data-command="/aiuto">Comandi</button><button type="button" data-action="memo">Salva brief</button></div>
  <div class="raptor-log" role="log" aria-label="Conversazione" aria-live="polite"></div>
  <form class="raptor-form"><textarea aria-label="Messaggio per Raptor" placeholder="Scrivi un'idea, chiedi uno storyboard o incolla un passaggio di consegne..." maxlength="6000" required></textarea>
   <label class="raptor-consent"><input type="checkbox" name="share">Consento, per questo messaggio, l'invio della domanda pubblicabile e degli ultimi scambi creativi già autorizzati ai provider esterni. Non inserire password, token o dati riservati.</label>
   <div class="raptor-actions"><button type="submit" class="primary">Invia a Raptor</button><button type="button" data-action="short">Accoda il testo come short</button><button type="button" data-action="reload">Rileggi memoria</button><button type="button" data-action="export">Esporta memoria</button><button type="button" data-action="clear">Cancella memoria</button></div>
  </form>
  <div class="raptor-status" role="status"></div>
 </section>
 <section class="panel"><div class="bar"><h2>Comandi operativi</h2></div><div class="raptor-tools"><a href="#control">Centro operativo</a><a href="#archive">Archivio e video</a><a href="#pulse">Diagnostica IA</a><button type="button" data-mode="paused">Metti in pausa Studio</button><button type="button" data-mode="auto">Riprendi Studio</button><button type="button" data-mode="production">Modalità produzione</button></div><p><small>Le azioni valgono dal prossimo turno e richiedono conferma. Nessuna pubblicazione automatica da questa chat.</small></p></section>`;
 const $=s=>root.querySelector(s),log=$('.raptor-log'),input=$('textarea'),share=$('[name=share]'),status=$('.raptor-status');
 function notice(s){if(valid()&&!closed)status.textContent=s}
 function setBusy(v){busy=v;root.classList.toggle('raptor-busy',v);for(const b of root.querySelectorAll('button'))b.disabled=v;}
 function bubble(text,label,kind){
  const n=document.createElement('div'),meta=document.createElement('small'),body=document.createElement('div');
  n.className='raptor-bubble '+kind;meta.textContent=label;body.textContent=text;n.append(meta,body);log.append(n);
 }
 function draw(){
  log.replaceChildren();
  if(!turns.length)bubble('Ciao Mirko! Sono Raptor. Puoi controllare lo Studio con Stato Studio oppure passarmi un brief. Per una risposta creativa, autorizza il provider prima di inviare.','Raptor · guida locale','raptor-answer');
  for(const t of turns){bubble(t.prompt,'Tu · '+new Date(t.created_at).toLocaleString('it-IT',{timeZone:'Europe/Rome'}),'raptor-user');bubble(t.reply,'Raptor · '+t.source,'raptor-answer')}
  log.scrollTop=log.scrollHeight;
 }
 async function call(path,init={}){
  const response=await request(path,init);
  if(!response.ok)throw Error(String(response.status));return response.json();
 }
 const post=(path,body)=>call(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 async function load(){
  if(!valid()||closed||busy)return;setBusy(true);notice('Carico la memoria…');
  try{const x=await call('/api/raptor');if(!valid()||closed)return;turns=x.turns??[];draw();notice('Ultime '+x.limit+' conversazioni conservate. Limite IA: '+x.externalDailyLimit+' richieste al giorno.')}
  catch{notice('Memoria non disponibile o protezione costi attiva. Premi Rileggi memoria per riprovare.')}
  finally{if(valid()&&!closed)setBusy(false)}
 }
 async function chat(text,consent=false){
  if(busy||!valid()||closed||!text.trim())return;
  if(text.length>6000)return notice('Massimo 6000 caratteri per messaggio.');
  setBusy(true);notice(consent?'Raptor consulta i motori autorizzati…':'Raptor legge il registro o salva la nota…');
  try{const x=await post('/api/raptor',{action:'chat',prompt:text,share:consent});if(!valid()||closed)return;
   turns=[...turns,x.turn].slice(-60);draw();if(input.value===text||input.value.trim()===text.trim())input.value='';share.checked=false;notice('Memoria aggiornata.')
  }catch{notice('Risposta non confermata. Il testo resta nel campo; rileggi la memoria prima di riprovare.')}
  finally{if(valid()&&!closed)setBusy(false)}
 }
 async function sendShort(){
  const text=input.value.trim();
  if(text.length<10||text.length>1500)return notice('Per accodare uno short, scrivi nel campo da 10 a 1500 caratteri di brief.');
  if(!window.confirm('Accodare questa idea come nuovo short?\n\n'+text))return;
  setBusy(true);notice('Invio il brief al registro Studio…');
  try{
   const x=await post('/api/studio',{idea:text,kind:'short',episodes:1});if(!valid()||closed)return;
   const story=x.stories?.find(s=>s.idea===text&&s.kind==='short');
   notice(story?'Brief registrato (#'+story.id+'). La lavorazione dipende dalla coda e dai motori disponibili.':'Richiesta accettata dal server; verifica la coda prima di ripetere.');
   input.value='';share.checked=false;refresh();
  }catch{notice('Creazione non confermata. Controlla la coda, non presumere che sia stata creata.')}
  finally{if(valid()&&!closed)setBusy(false)}
 }
 async function mode(value){
  if(!window.confirm('Confermi la modalità Studio: '+value+'?'))return;
  setBusy(true);notice('Salvo la modalità…');
  try{const x=await post('/api/studio/control',{mode:value});if(valid()&&!closed){notice(x.mode===value?'Modalità confermata: '+value+'. Vale dal prossimo turno.':'Cambio modalità non confermato.');refresh()}}
  catch{notice('Cambio non confermato. Verifica nel Centro operativo.')}
  finally{if(valid()&&!closed)setBusy(false)}
 }
 function exportMemory(){
  const text=['# Memoria AION Raptor',...turns.map(t=>'## '+new Date(t.created_at).toISOString()+'\nUtente: '+t.prompt+'\n\nRaptor ('+t.source+'): '+t.reply)].join('\n\n');
  const url=URL.createObjectURL(new Blob([text],{type:'text/markdown;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='AION_Raptor_memoria.md';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 async function clear(){
  if(!window.confirm('Cancellare definitivamente le ultime conversazioni Raptor salvate nel database?'))return;
  setBusy(true);
  try{await post('/api/raptor',{action:'clear',confirm:true});if(valid()&&!closed){turns=[];draw();notice('Cronologia cancellata. La quota IA non viene azzerata.')}}
  catch{notice('Cancellazione non confermata.')}
  finally{if(valid()&&!closed)setBusy(false)}
 }
 root.querySelector('form').onsubmit=e=>{e.preventDefault();chat(input.value,share.checked)};
 root.addEventListener('click',e=>{
  if(busy||closed||!valid())return;const b=e.target.closest('button');if(!b)return;
  if(b.dataset.command)chat(b.dataset.command,false);
  if(b.dataset.mode)mode(b.dataset.mode);
  if(b.dataset.action==='memo'){const t=input.value.trim();if(t)chat('/memo '+t,false);else notice('Incolla il brief nel campo, poi premi Salva brief.')}
  if(b.dataset.action==='short')sendShort();
  if(b.dataset.action==='reload')load();
  if(b.dataset.action==='export')exportMemory();
  if(b.dataset.action==='clear')clear();
 });
 draw();load();
 return {show(v){root.hidden=!v},close(){closed=true;turns=[];root.replaceChildren();root.hidden=true}};
}
