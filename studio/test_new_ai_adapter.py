import unittest, hashlib, json
from datetime import datetime,timezone
from io import BytesIO
from ai_candidates import list_candidates
from ai_router import plan
from comfy_adapter import submit,status,BASE
class Opener:
    def __init__(self): self.calls=[]
    def open(self,req,timeout=20):
        self.calls.append(req)
        if req.get_method()=="POST": return BytesIO(b'{"prompt_id":"local-test"}')
        return BytesIO(b'{"local-test":{"status":{"status_str":"success","completed":true},"outputs":{"4":{"images":[]}}}}')
class LocalAI(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,28,tzinfo=timezone.utc)
        self.workflow={"1":{"class_type":"TestNode","inputs":{}}}
        digest=hashlib.sha256(json.dumps(self.workflow,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
        self.manifest={"model":"wan-vace-1.3b","task":"controlled-video","runtime":"local_comfyui","endpoint":BASE,"verified":True,"zero_cost":True,"hard_budget_cap":True,"commercial_license_verified":True,"workflow_reviewed":True,"offline_worker_verified":True,"evidence_id":"synthetic-only","expires_at":"2026-12-29T00:00:00Z","workflow_sha256":digest,"approved_node_classes":["TestNode"]}
    def test_candidate_not_enabled_by_registry_alone(self):
        names={r["model"]:r["status"] for r in list_candidates()}
        self.assertEqual(names["hunyuanvideo-1.5"],"blocked")
        self.assertEqual(plan("controlled-video",[],now=self.now)["status"],"blocked")
    def test_queue_then_status(self):
        o=Opener();r=submit(self.manifest,self.workflow,now=self.now,opener=o)
        self.assertEqual(r["status"],"queued");self.assertFalse(r["execution_complete"])
        self.assertEqual(o.calls[0].full_url,BASE+"/prompt")
        self.assertTrue(status(r["prompt_id"],opener=o)["execution_complete"])
    def test_fail_closed(self):
        for bad in [{"endpoint":"https://paid.example"},{"zero_cost":False},{"commercial_license_verified":False},{"offline_worker_verified":False},{"workflow_sha256":"x"},{"approved_node_classes":["Other"]},{"expires_at":"2025-01-01T00:00:00Z"},{"model":"hunyuanvideo-1.5","task":"video"}]:
            o=Opener()
            with self.assertRaises(ValueError): submit({**self.manifest,**bad},self.workflow,now=self.now,opener=o)
            self.assertEqual(o.calls,[])
if __name__=="__main__": unittest.main()
