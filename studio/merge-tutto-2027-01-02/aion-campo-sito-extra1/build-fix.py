import pathlib,sys
p=pathlib.Path(sys.argv[1]); s=p.read_text()
def rep(a,b,n=1):
 global s; c=s.count(a); assert c>=n,(a[:80],c); s=s.replace(a,b,n)
# CSS mobile/accessibilita
rep('</style>','@media(max-width:800px){button,a.primary,a.ghost,input,select,textarea{min-height:44px}input,select,textarea{font-size:16px}small{font-size:12.5px}}\n</style>')
s=s.replace('#7c5cff','#6d4aff')
# helper storage/caption + packageText sicuro
old_start=s.index('function packageText(v)')
old_end=s.index('\n',old_start)
new_pkg="""const safeGet=k=>{try{return localStorage.getItem(k)}catch{return null}}
const savedCaption=v=>safeGet('aion-caption-'+v.id)||captionOf(v,'tiktok')
function packageText(v,caption){const m=v&&v.metadata;if(!m)return '';const yt=m.platforms?.youtube||{},tt=m.platforms?.tiktok||{},ig=m.platforms?.instagram||{};return ['PACCHETTO PUBBLICAZIONE AION','Canali: YouTube @AION-STUDIO-i7z · TikTok @aionstudio2026 · Instagram @aionstudio2027','Upload manuale: https://www.youtube.com/upload · https://www.tiktok.com/upload','','TITOLO YOUTUBE',m.title||'','','DESCRIZIONE YOUTUBE',yt.description||'','','HASHTAG YOUTUBE',yt.hashtags||'','','CAPTION TIKTOK',caption||tt.description||'','','HASHTAG TIKTOK',tt.hashtags||'','','DESCRIZIONE INSTAGRAM',ig.description||'','','HASHTAG INSTAGRAM',ig.hashtags||'','','COPERTINA: '+(m.coverText||''),'PLAYLIST: '+(m.playlist||''),'PUBBLICO: '+(m.audience?.note_it||''),'IA: '+(m.aiDisclosure?.note_it||''),'VISIBILITÀ: Pubblico','PROGRAMMA: '+(m.schedule?.suggestion_it||''),'COMMENTO FISSATO: '+(m.pinnedComment||''),'NOME FILE: '+(m.cleanFilename||'')].join('\\n')}"""
s=s[:old_start]+new_pkg+s[old_end:]
rep("(v.metadata.cleanFilename||'aion-video.mp4')","(v?.metadata?.cleanFilename||'aion-video.mp4')")
# caption modificabile: id + valore salvato
rep("<label>Caption (modificabile)<textarea rows=\"3\">'+E(captionOf(approveV,'tiktok'))+'</textarea></label>",
    "<label>Caption (modificabile)<textarea id=\"approve-caption\" data-caption-for=\"'+approveV.id+'\" rows=\"3\">'+E(savedCaption(approveV))+'</textarea></label>")
# publish: leggi/salva/invia caption, pacchetto con caption editata
rep("const label=pub.innerHTML;pub.disabled=true;",
    "const capEl=document.querySelector('[data-caption-for=\"'+pub.dataset.publish+'\"]');const caption=capEl?capEl.value.trim():'';if(caption)try{localStorage.setItem('aion-caption-'+pub.dataset.publish,caption)}catch{}\n  const label=pub.innerHTML;pub.disabled=true;")
rep("channels:(v&&v.channels&&v.channels.length?v.channels:['youtube','tiktok','instagram'])})",
    "channels:(v&&v.channels&&v.channels.length?v.channels:['youtube','tiktok','instagram']),caption:caption||undefined})")
rep("const pkg=packageText(v)","const pkg=packageText(v,caption)")
# manual-done render sicuro
s=s.replace("localStorage.getItem('aion-manual-'+v.id)","safeGet('aion-manual-'+v.id)")
# sposta handler resume/copy/download/manual prima di if(!d)
a=s.index(" const resume=e.target.closest('[data-resume]')")
b=s.index(" const copyF=e.target.closest('[data-copy-field]')")
seg=s[a:b]; s=s[:a]+s[b:]
seg=seg.replace("if(localStorage.getItem(k)){if(confirm('Già segnato caricato a mano. Vuoi togliere il segno?'))localStorage.removeItem(k)}\n  else localStorage.setItem(k,new Date().toISOString())",
"try{if(localStorage.getItem(k)){if(confirm('Già segnato caricato a mano. Vuoi togliere il segno?'))localStorage.removeItem(k)}else localStorage.setItem(k,new Date().toISOString())}catch{notice('Segno non salvato: storage del browser bloccato.')}")
seg=seg.replace("if(dlPkg){downloadPackage(cp?.imports?.find(x=>x.id===+dlPkg.dataset.downloadPackage));return}",
"if(dlPkg){try{downloadPackage(cp?.imports?.find(x=>x.id===+dlPkg.dataset.downloadPackage))}catch{notice('Pacchetto non pronto: ricarica i dati e riprova.')}return}")
seg=seg.replace("if(copyPkg){await copyText(packageText(cp?.imports?.find(x=>x.id===+copyPkg.dataset.copyPackage)),'Pacchetto completo copiato: incollalo dove serve.');return}",
"if(copyPkg){const t=packageText(cp?.imports?.find(x=>x.id===+copyPkg.dataset.copyPackage));if(t)await copyText(t,'Pacchetto completo copiato: incollalo dove serve.');else notice('Pacchetto non pronto: ricarica i dati e riprova.');return}")
rep(" if(!d)return\n const jump=",seg+" if(!d)return\n const jump=")
# pre-check upload client
rep("const chosen=file=>{if(!file)return;picker._file=file;",
"const chosen=file=>{if(!file)return;if(file.size>100*1048576){notice('File troppo grande: massimo 100 MB. Comprimilo o dividilo e riprova.');return}if(file.type&&!file.type.startsWith('video/')){notice('Questo non sembra un video: scegli un file MP4 o MOV.');return}picker._file=file;")
rep("async function uploadVideoFile(file,meta,resumeId){\n const status=",
"async function uploadVideoFile(file,meta,resumeId){\n if(file.size>100*1048576)throw Error('file troppo grande: massimo 100 MB');if(file.type&&!file.type.startsWith('video/'))throw Error('questo non sembra un video: scegli MP4 o MOV')\n const status=")
# guard view sconosciuta: mai pagina vuota/TypeError
rep(" // Il video che stai guardando resta lo stesso, al punto in cui era.",
" if(!view){$('out').innerHTML=panel('Pagina non trovata',empty('Questa sezione non esiste. Torna alla home AION.'));return}\n // Il video che stai guardando resta lo stesso, al punto in cui era.")
p.write_text(s); print('patch OK',len(s))
