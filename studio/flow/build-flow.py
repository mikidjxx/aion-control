#!/usr/bin/env python3
"""Integra Google Flow dentro aion-control: sezione #flow manuale guidata.
Niente API, niente scraping, niente carta: AION prepara pacchetto prompt+keyframe,
Mirko genera in Flow (login suo), scarica, reimporta in #import, QA checklist qui.
"""
import pathlib
src = pathlib.Path.home()/"workspace/aion-fix-pubblica/public/index.html"
out = pathlib.Path.home()/"workspace/your_files/aion-flow-integrazione/public/index.html"
s = src.read_text()
def rep(a,b):
    global s
    assert a in s, a[:80]
    s = s.replace(a,b,1)

rep("publish:'Pubblica',library:'Libreria'","publish:'Pubblica',library:'Libreria',flow:'Google Flow'")
rep("bell:'M18 9a6","flow:'M4 5h16v14H4z M10 9.5l5 2.5-5 2.5z',bell:'M18 9a6")
rep("const flowPages=['panel','engine','import','publish','library','design']",
    "const flowPages=['panel','engine','import','publish','library','design','flow']")
rep("['engine-live','Motore live'],['import','Importa']",
    "['engine-live','Motore live'],['flow','Google Flow'],['import','Importa']")
rep("publish:publishPage,library:libraryPage,","publish:publishPage,library:libraryPage,flow:flowPage,")
rep("'engine','publish','library','engine-live','design']","'engine','publish','library','engine-live','design','flow']")

FLOW_JS = r'''
const FLOW_ID='Vertical 9:16 film-3D cartoon, volcano arena at dusk, turquoise water moat with exactly one megalodon fin, monster crowd, lava cracks. LEFT: Aion, 2.6m humanized turquoise shark head, golden lion mane, exactly one gold tooth, black battle tuxedo with gold trim, gold gazelle tie. RIGHT: original giant gorilla rival, 4.2m, left eye missing with closed scar, only right eye glowing red. Stable anatomy, no extra characters, no text, no signs, one simple camera move, readable acting, weight and contact shadows.';
const FLOW_SHOTS=[
{id:'morso',n:1,t:'Morso gigante',img:'/flow/shot4-bite-end.jpg',dur:'8s',prompt:FLOW_ID+' ACTION 0-2s crouch anticipation, 2-5s Aion lunges and giant jaw bites the rival shoulder plate, sparks and stone chips, 5-8s rival staggers dizzy with stars, Aion victory bounce. Slow lateral tracking, no cut.'},
{id:'ruggito',n:2,t:'Ruggito dorato',img:'/flow/shot3-golden-roar-peak.jpg',dur:'8s',prompt:FLOW_ID+' ACTION 0-2s deep inhale chest expands, 2-6s golden roar shockwave rings push dust and embers, mane and tie flutter, rival braces, 6-8s grin with one gold tooth. Slow push-in, no cut.'},
{id:'slam',n:3,t:'Slam rivale',img:'/flow/shot2-slam-peak.jpg',dur:'8s',prompt:FLOW_ID+' ACTION 0-2s rival raises both fists, red right eye flares, 2-5s ground slam cracks basalt, lava light bursts in cracks, Aion hops back, 5-8s rival chest-beat roar. Low angle slow push-in, no cut.'},
{id:'faceoff',n:4,t:'Face-off arena',img:'/flow/shot1-faceoff-start.jpg',dur:'8s',prompt:FLOW_ID+' ACTION 0-3s both walk in and stop facing each other, crowd jumps, 3-6s staredown, Aion grin, rival snorts steam, megalodon fin circles once, 6-8s both crouch ready. Wide slow push-in, no cut.'},
{id:'vittoria',n:5,t:'Vittoria e megalodonte',img:'/flow/shot4-bite-end.jpg',dur:'8s',prompt:FLOW_ID+' ACTION 0-3s rival sits dizzy, Aion raises both arms, 3-6s exactly one megalodon breaches from the turquoise moat behind them, splash sparkles, 6-8s Aion wink and gold tooth glint, crowd confetti embers. Slow pull-back, no cut.'}];
const FLOW_QA=['Identità: Aion sinistra 2,6m, rivale destra 4,2m, scala circa 1,6x','Esattamente 1 dente oro, cravatta gazzelle visibile','Rivale: occhio sinistro mancante/cicatrice, solo destro rosso','Esattamente 1 megalodonte, niente personaggi extra','Niente testo, cartelli o sottotitoli nel video','Anatomia stabile: mani, mascella e criniera non si deformano','Un solo movimento camera, azione leggibile, contatto col suolo','Verticale 9:16, circa 8s, audio presente o silenzio voluto'];
function flowPage(){
 const done=k=>{try{return !!localStorage.getItem('aion-flow-'+k)}catch{return false}};
 const cards=FLOW_SHOTS.map(x=>'<article class="panel"><div class="bar"><h2>'+x.n+'. '+E(x.t)+'</h2><small>Veo Lite · '+x.dur+' · 720p</small></div>'
  +'<img src="'+x.img+'" alt="Keyframe '+E(x.t)+'" style="width:180px;max-width:45vw;aspect-ratio:9/16;object-fit:cover;border-radius:16px;border:3px solid var(--line)">'
  +'<p><small>1) Scarica keyframe 2) Copia prompt 3) In Flow: Frames to Video, carica keyframe, incolla prompt, 8s</small></p>'
  +'<div class="copy-row"><a class="ghost" href="'+x.img+'" download>Scarica keyframe</a>'
  +'<button class="primary" data-flow-copy="'+x.id+'">Copia prompt</button>'
  +'<a class="ghost" href="https://labs.google/fx/tools/flow" target="_blank" rel="noopener">Apri Google Flow</a></div>'
  +'<details><summary>Prompt pronto (inglese)</summary><textarea rows="6" readonly>'+E(x.prompt)+'</textarea></details>'
  +'<label><input type="checkbox" data-flow-done="'+x.id+'" '+(done(x.id)?'checked':'')+'> Clip generata e scaricata</label></article>').join('');
 const qa=FLOW_QA.map((q,i)=>'<label style="display:block;margin:8px 0"><input type="checkbox" data-flow-qa="'+i+'" '+(done('qa'+i)?'checked':'')+'> '+E(q)+'</label>').join('');
 return panel('Google Flow dentro AION','<p><b>Come funziona:</b> AION prepara keyframe e prompt qui dentro. Tu fai login in Flow col tuo account, generi <b>una clip alla volta</b> (circa 5 Veo Lite 8s al giorno gratis, evita 15:00-18:00), scarichi il video e lo <a href="#import">reimporti in AION</a>. Niente API, niente scraping, niente carta: se Flow chiede pagamento, fermati.</p><p><small>Ordine valore: morso, ruggito, slam, face-off, vittoria. QA dopo ogni clip prima della prossima: se bocciata, rigenera solo quella.</small></p>')
  +'<div class="stack">'+cards+'</div>'
  +panel('QA clip Flow prima di importare',qa+'<p class="space"><a class="primary" href="#import">Importa la clip in AION →</a></p><p><small>Checklist salvata su questo dispositivo. In Importa scegli scopo Pubblicazione e canali: il pacchetto titolo/descrizione/hashtag lo prepara AION in Pubblica.</small></p>');
}
'''
rep("function importPage(){", FLOW_JS + "\nfunction importPage(){")

# click handlers before if(!d)return guard: copy prompt + checklist persistence
rep(" if(!d)return\n const jump=",
""" const flowCopy=e.target.closest('[data-flow-copy]')
 if(flowCopy){const x=FLOW_SHOTS.find(v=>v.id===flowCopy.dataset.flowCopy);await copyText(x?x.prompt:'','Prompt Flow copiato: incollalo in Google Flow.');return}
 const flowChk=e.target.closest('[data-flow-done],[data-flow-qa]')
 if(flowChk){const k='aion-flow-'+(flowChk.dataset.flowDone||('qa'+flowChk.dataset.flowQa));try{flowChk.checked?localStorage.setItem(k,'1'):localStorage.removeItem(k)}catch{} return}
 if(!d)return
 const jump=""")

out.write_text(s)
print("OK", len(s), "flowPage" in s, s.count("data-flow-copy"))
