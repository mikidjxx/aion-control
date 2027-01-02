#!/usr/bin/env python3
import json, re, subprocess, pathlib
here = pathlib.Path(__file__).parent
orig = open('/home/hatch/workspace/aion-flow-merge-work/public/index.html', encoding='utf-8').read()
patched = open(here / 'index-patched.html', encoding='utf-8').read()
checks = []
def check(name, ok, detail=''):
    checks.append({'name': name, 'ok': bool(ok), 'detail': detail})

# bug originali presenti prima, assenti dopo
check('bug-esempi-prima', "describeState.overrides={};await describePreviewCall()})" in orig)
check('bug-esempi-risolto', "await describePreviewCall({text:ex})" in patched)
check('stile-letto', "$('describe-style')?.value" in patched and 'style:sty' in patched)
check('stile-non-letto-prima', "$('describe-style')" not in orig)
check('contatore-live', 'id="describe-count"' in patched and "c.textContent=dtext.value.length" in patched)
check('feedback-cta', 'Capisco la tua idea…' in patched and 'Accodamento…' in patched)
check('guard-busy', 'if(describeState.busy)return' in patched)
check('chip-fuori-guard-form', patched.count("document.querySelectorAll('[data-plan-chip]')") == 1)
check('engine-form-guard', 'Dati motore non ancora pronti' in patched and 'Number.isFinite' in patched)
check('retry-feedback', 'Rimetto in coda…' in patched)
check('focus-preservato', "field==='describe-text'" in patched)
check('css-mobile-toccabile', '#describe-text{width:100%;min-height:132px;font-size:17px' in patched
      and '.describe-opts select' in patched and 'min-height:50px;font-size:16px' in patched)
check('css-cta-bella', 'linear-gradient(90deg,#ffd23f,#ffb84d)' in patched)
check('nessun-segreto', not re.search(r'(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,})', patched))

# sintassi JS
script = re.findall(r'<script>(.*?)</script>', patched, re.S)[-1]
pathlib.Path('/tmp/aion-fix3-gate.js').write_text(script, encoding='utf-8')
r = subprocess.run(['node', '--check', '/tmp/aion-fix3-gate.js'], capture_output=True, text=True)
check('node-check', r.returncode == 0, r.stderr[:200])

# test funzionale: chip esempio con textarea vuota deve inviare il testo dell'esempio
fn = re.search(r'async function describePreviewCall\(extra=\{\}\)\{.*?\n\}', patched, re.S).group(0)
test = """
let sent=null, focused=false, notices=[];
const describeState={text:'',busy:false,plan:null,aiNote:'',overrides:{}};
const $=id=>id==='describe-text'?{value:'',focus(){focused=true}}:null;
const render=()=>{}; const notice=s=>notices.push(s);
const controlPost=async(p,b)=>{sent=b;return{plan:{title:'ok'},hint:'fatto'}};
""" + fn + """
(async()=>{
  await describePreviewCall({text:'gara nel vulcano, vince il criceto'});
  console.log(JSON.stringify({desc:sent&&sent.description,busy:describeState.busy}));
  sent=null; await describePreviewCall({text:'  '});
  console.log(JSON.stringify({emptySent:sent,focused}));
  describeState.busy=true; sent=null; await describePreviewCall({text:'x'});
  console.log(JSON.stringify({busySent:sent}));
})();
"""
pathlib.Path('/tmp/aion-fix3-test.js').write_text(test, encoding='utf-8')
r = subprocess.run(['node', '/tmp/aion-fix3-test.js'], capture_output=True, text=True)
lines = [json.loads(x) for x in r.stdout.strip().splitlines()] if r.returncode == 0 else []
check('test-esempio-invia-testo', lines and lines[0]['desc'] == 'gara nel vulcano, vince il criceto' and lines[0]['busy'] is False, r.stdout + r.stderr[:200])
check('test-vuoto-focus', len(lines) > 1 and lines[1]['emptySent'] is None and lines[1]['focused'] is True)
check('test-busy-blocca-doppio', len(lines) > 2 and lines[2]['busySent'] is None)

gate = {'task': 'FixCreaVideo3', 'pass': all(c['ok'] for c in checks),
        'checks': checks, 'passed': sum(c['ok'] for c in checks), 'total': len(checks)}
open(here / 'gate.json', 'w', encoding='utf-8').write(json.dumps(gate, ensure_ascii=False, indent=2))
print(json.dumps(gate, ensure_ascii=False, indent=2))
