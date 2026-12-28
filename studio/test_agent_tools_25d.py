import unittest
from datetime import datetime,timezone
from tool_manager import invoke,catalog
from ai_router import plan

class AgentTools(unittest.TestCase):
    def test_motion_actions(self):
        track=invoke("motion",{"name":"run_leg","duration":2,"base":[0,0,0]})
        self.assertEqual(len(track),49)
        result=invoke("actions",{"keys":track,"events":[{"kind":"pulse","start":0,"end":2,"offset":[0,0,10]}],"duration":2})
        self.assertAlmostEqual(result[24][3]-track[24][3],10)
    def test_catalog(self):
        self.assertEqual(len(catalog()),11)
        self.assertEqual(len(invoke("motion_presets",{})),13)
    def test_forbidden(self):
        with self.assertRaises(ValueError): invoke("shell",{"cmd":"ls"})
        with self.assertRaises(ValueError): invoke("cloth",{"duration":10000,"base":[0,0,0]})
        with self.assertRaises(ValueError): invoke("ai_plan",{"task":"vision","runtimes":[]})
    def test_router(self):
        now=datetime(2026,12,28,tzinfo=timezone.utc)
        record={"model":"sam2","provider":"test-fixture","verified":True,"zero_cost":True,"hard_budget_cap":True,"commercial_license_verified":True,"remaining":2,"quality":8,"latency":1,"evidence_id":"synthetic-test","expires_at":"2026-12-29T00:00:00Z","secret":"not-exposed"}
        result=plan("segmentation",[record],now=now)
        self.assertEqual(result["status"],"eligible_for_reservation")
        self.assertFalse(result["execution"])
        self.assertNotIn("secret",result["candidates"][0])
        for bad in [{"expires_at":"2026-12-27T00:00:00Z"},{"remaining":0},{"zero_cost":False},{"commercial_license_verified":False},{"evidence_id":""},{"remaining":float("nan")}]:
            self.assertEqual(plan("segmentation",[{**record,**bad}],now=now)["status"],"blocked")
        self.assertEqual(invoke("ai_plan",{"task":"depth"})["status"],"blocked")
if __name__=="__main__": unittest.main()
