import json,pathlib
orig=pathlib.Path('/home/hatch/workspace/aion-flow-merge-work/public/index.html').read_text()
s=pathlib.Path('/tmp/aion-index-extra1.html').read_text()
checks={
 'caption_id_e_salvataggio':'data-caption-for' in s and "localStorage.setItem('aion-caption-'" in s and 'caption:caption||undefined' in s,
 'handler_prima_guard_dati':s.index("[data-resume]")<s.index("if(!d)return") and s.index("[data-manual-done]")<s.index("if(!d)return"),
 'package_guard':"m.platforms?.youtube" in s and "m.audience?.note_it" in s,
 'precheck_upload_100mb_tipo':s.count('100*1048576')>=2 and 'non sembra un video' in s,
 'manual_storage_try':"safeGet('aion-manual-'" in s and 'storage del browser bloccato' in s,
 'view_guard_no_pagina_vuota':'if(!view){' in s,
 'touch44_font16':'min-height:44px' in s and 'textarea{font-size:16px}' in s,
 'nessuna_rimozione_flow_publish':'flowPage' in s and 'Accodamento…' in s,
}
gate={'pass':all(checks.values()),'checks':checks,'bytes_prima':len(orig.encode()),'bytes_dopo':len(s.encode()),'delta':len(s.encode())-len(orig.encode())}
pathlib.Path('/home/hatch/workspace/your_files/aion-campo-sito-extra1/gate.json').write_text(json.dumps(gate,ensure_ascii=False,indent=2))
print(json.dumps(gate,ensure_ascii=False,indent=2))
