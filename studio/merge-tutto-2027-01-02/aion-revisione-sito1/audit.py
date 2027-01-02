import re, collections, json, os
SRC='/home/hatch/workspace/aion-flow-merge-work/public/index.html'
h=open(SRC,encoding='utf-8',errors='replace').read()
out={'bytes':len(h.encode())}
pats={
 'data_route':r'data-route=["\']([\w-]+)',
 'hash_href':r'href=["\']#([\w-]+)',
 'hash_set':r'location\.hash\s*=\s*["\']#?([\w-]+)',
 'data_action':r'data-action=["\']([\w-]+)',
 'fetch_url':r'fetch\(["\'`]([^"\'`]{1,90})',
 'api_ref':r'["\'`](/api/[\w\-/]+)',
}
for name,pat in pats.items():
    out[name]=dict(collections.Counter(re.findall(pat,h)).most_common(60))
for name,pat in {'data_publish':r'data-publish','buttons':r'<button','onclick':r'onclick=',
 'click_listeners':r'addEventListener\(["\']click','disabled':r'\bdisabled\b',
 'todo':r'TODO|FIXME','console_error':r'console\.error','alert':r'\balert\('}.items():
    out[name]=len(re.findall(pat,h))
ids=re.findall(r'\bid=["\']([\w-]+)["\']',h)
out['ids_total']=len(ids)
out['ids_dup_static']=[k for k,v in collections.Counter(ids).items() if v>1][:30]
fns=set(re.findall(r'function\s+(\w+)\s*\(',h))
out['functions']=len(fns)
out['page_fns']=sorted(f for f in fns if f.endswith('Page'))
# route map literal search
m=re.search(r'(?:const|let|var)\s+\w*[Rr]outes?\w*\s*=\s*\{([^}]{0,3000})\}',h)
out['route_map_raw']=(m.group(0)[:1500] if m else None)
# nav labels
nav=re.findall(r'data-route=["\']([\w-]+)["\'][^>]*>([^<]{1,40})',h)
out['nav_labels']=nav[:40]
# handlers: querySelectorAll data-*
out['data_selectors']=dict(collections.Counter(re.findall(r'\[data-([\w-]+)\]',h)).most_common(40))
out['data_attrs_used']=dict(collections.Counter(re.findall(r'\sdata-([\w-]+)=',h)).most_common(40))
# getElementById targets missing static id (may be dynamic)
geb=set(re.findall(r'getElementById\(["\']([\w-]+)["\']\)',h))
out['geb_missing_static']=sorted(geb-set(ids))[:40]
os.makedirs('/home/hatch/workspace/your_files/aion-revisione-sito1',exist_ok=True)
json.dump(out,open('/home/hatch/workspace/your_files/aion-revisione-sito1/audit.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(out,indent=1,ensure_ascii=False)[:7000])
