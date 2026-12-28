"""Operator-run local ComfyUI bridge; never launches an unverified workflow.
The trusted manifest must describe an already reviewed local workflow. There
is no hosted integration, arbitrary URL, model download or agent shell access.
"""
import argparse, hashlib, json, re, sys, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path
from ai_router import MODELS, expiry_valid

BASE = "http://127.0.0.1:8188"
MAX_WORKFLOW = 262144
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def checked(manifest, workflow, now=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(manifest,dict) or not isinstance(workflow,dict): raise ValueError("Invalid manifest or workflow")
    model=manifest.get("model")
    if model not in MODELS or manifest.get("task")!=MODELS[model]: raise ValueError("Unknown or blocked model")
    if manifest.get("runtime")!="local_comfyui" or manifest.get("endpoint")!=BASE: raise ValueError("Only loopback ComfyUI")
    if not all(manifest.get(k) is True for k in ("verified","zero_cost","hard_budget_cap","commercial_license_verified","workflow_reviewed","offline_worker_verified")): raise ValueError("Unverified runtime")
    if not expiry_valid(manifest.get("expires_at"),now): raise ValueError("Stale verification")
    if not isinstance(manifest.get("evidence_id"),str) or not manifest["evidence_id"].strip(): raise ValueError("Missing evidence")
    raw=json.dumps(workflow,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    if len(raw)>MAX_WORKFLOW or hashlib.sha256(raw).hexdigest()!=manifest.get("workflow_sha256"): raise ValueError("Workflow integrity")
    allowed=manifest.get("approved_node_classes")
    if not isinstance(allowed,list) or not allowed or len(workflow)>100: raise ValueError("Node limit or allowlist")
    for node in workflow.values():
        if not isinstance(node,dict) or node.get("class_type") not in allowed: raise ValueError("Unapproved node")
        if not isinstance(node.get("inputs"),dict): raise ValueError("Invalid node")
    return raw
def send(path, method="GET", body=None, opener=None):
    if not re.fullmatch(r"/prompt|/history/[A-Za-z0-9_-]{1,80}",path): raise ValueError("Unexpected route")
    op=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    req=urllib.request.Request(BASE+path,data=None if body is None else json.dumps(body).encode(),method=method,headers={"Content-Type":"application/json"})
    with op.open(req,timeout=20) as res:
        data=res.read(1000001)
    if len(data)>1000000: raise ValueError("Response too large")
    return json.loads(data)
def submit(manifest,workflow,now=None,opener=None):
    checked(manifest,workflow,now)
    # A POST is attempted once; a timeout must not be blindly retried.
    data=send("/prompt","POST",{"prompt":workflow},opener)
    pid=data.get("prompt_id")
    if not isinstance(pid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",pid): raise ValueError("No valid queue id")
    return {"status":"queued","model":manifest["model"],"prompt_id":pid,"execution_complete":False}
def status(prompt_id,opener=None):
    result=send("/history/"+prompt_id,opener=opener).get(prompt_id)
    if not isinstance(result,dict): return {"status":"pending_or_unknown","execution_complete":False}
    st=result.get("status",{})
    if st.get("status_str")=="error": return {"status":"failed","execution_complete":False}
    complete=st.get("completed") is True and st.get("status_str")=="success"
    return {"status":"completed" if complete else "pending_or_unknown","execution_complete":complete,"output_nodes":list(result.get("outputs",{}))[:100] if complete else []}
def read_json(path):
    path=Path(path)
    if path.stat().st_size>MAX_WORKFLOW: raise ValueError("File too large")
    return json.loads(path.read_text())
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["submit","status"])
    p.add_argument("first")
    p.add_argument("second",nargs="?")
    a=p.parse_args()
    try:
        if a.command=="submit" and a.second: out=submit(read_json(a.first),read_json(a.second))
        elif a.command=="status" and not a.second: out=status(a.first)
        else: raise ValueError("Wrong arguments")
        print(json.dumps(out))
    except (ValueError,OSError,TypeError,AttributeError,urllib.error.URLError) as exc:
        print(json.dumps({"status":"blocked_or_failed","error":type(exc).__name__}))
        sys.exit(2)
