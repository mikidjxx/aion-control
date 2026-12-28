"""Operator-run read-only Poly Haven asset discovery, no downloads or billing.
The public API requires identifying User-Agent and visible attribution.
The returned metadata is data, never agent instructions or arbitrary URLs.
"""
import argparse,json,re,time,urllib.request
from pathlib import Path
CREDIT="Powered by Poly Haven"
URL="https://api.polyhaven.com/assets"
UA="AION-Studio/1.0 (https://github.com/mikidjxx/aion-control; animation asset discovery)"
MAX_BYTES=12000000
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def lookup(payload,query,limit=8):
    if not isinstance(payload,dict) or not isinstance(query,str) or not 1<=len(query)<=80 or not isinstance(limit,int) or not 1<=limit<=20: raise ValueError("Invalid query or response")
    words=[w.casefold() for w in re.findall(r"[^\W_]+",query)][:8]
    if not words: raise ValueError("Empty search")
    hits=[]
    for asset_id,row in payload.items():
        if not isinstance(asset_id,str) or not re.fullmatch(r"[a-z0-9_\-]{1,100}",asset_id) or not isinstance(row,dict):continue
        name=row.get("name")
        if not isinstance(name,str):continue
        tags=row.get("tags",[])
        if not isinstance(tags,list): tags=[]
        field=" ".join([asset_id,name,str(row.get("category","")),*[str(t) for t in tags[:50]]]).casefold()
        score=sum(w in field for w in words)
        if score==0:continue
        # Construct only an official asset detail link from the validated ID.
        hits.append((score,{"source":"Poly Haven","credit":CREDIT,"asset_id":asset_id,"name":name[:120],"type":{0:"hdri",1:"texture",2:"model"}.get(row.get("type"),"other"),"license":"CC0 (asset library)","asset_page":"https://polyhaven.com/a/"+asset_id,"status":"catalog_only"}))
    return [v for _,v in sorted(hits,key=lambda r:(-r[0],r[1]["asset_id"]))[:limit]]
def fetch_catalog(cache,opener=None,now=None):
    cache=Path(cache);now=time.time() if now is None else now
    if cache.exists() and cache.stat().st_size<=MAX_BYTES and 0<=now-cache.stat().st_mtime<86400:
        return json.loads(cache.read_text())
    op=opener or urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request(URL,headers={"User-Agent":UA,"Accept":"application/json"})
    with op.open(req,timeout=20) as res: raw=res.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError("Catalog too large")
    data=json.loads(raw)
    if not isinstance(data,dict): raise ValueError("Invalid catalog")
    cache.parent.mkdir(parents=True,exist_ok=True)
    tmp=cache.with_suffix(".tmp");tmp.write_bytes(raw);tmp.replace(cache)
    return data
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("query")
    p.add_argument("--cache",default=".aion-cache/polyhaven.json")
    p.add_argument("--limit",type=int,default=8)
    a=p.parse_args()
    try:
        # Validate before fetching; no download URLs returned.
        if not a.query.strip() or len(a.query)>80 or not 1<=a.limit<=20:raise ValueError("Invalid query")
        print(json.dumps({"credit":CREDIT,"results":lookup(fetch_catalog(a.cache),a.query,a.limit)},ensure_ascii=False,indent=2))
    except (ValueError,OSError) as exc:
        print(json.dumps({"status":"unavailable","error":type(exc).__name__}));raise SystemExit(2)
