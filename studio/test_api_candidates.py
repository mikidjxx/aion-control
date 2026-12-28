import unittest,tempfile,json
from pathlib import Path
from io import BytesIO
from asset_sources import lookup, fetch_catalog, URL, CREDIT
from api_candidates import list_apis
class Stub:
    def __init__(self):self.calls=[]
    def open(self,req,timeout=20):
        self.calls.append(req)
        return BytesIO(json.dumps({"forest_rock":{"name":"Forest Rock","tags":["rock"],"type":1}}).encode())
class ApiTests(unittest.TestCase):
    def test_asset_search_and_credit(self):
        data={"rock":{"name":"Cave rock","type":1,"tags":["cave"]},"sky":{"name":"Sky","type":0},"../evil":{"name":"Rock"}}
        rows=lookup(data,"cave rock",8)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["credit"],CREDIT)
        self.assertEqual(rows[0]["asset_page"],"https://polyhaven.com/a/rock")
    def test_cache_and_header(self):
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/"cache.json";op=Stub()
            first=fetch_catalog(cache,op);self.assertEqual(first,fetch_catalog(cache,op))
            self.assertEqual(len(op.calls),1);self.assertEqual(op.calls[0].full_url,URL)
            self.assertIn("AION-Studio",op.calls[0].get_header("User-agent"))
    def test_block_billing(self):
        a={r["id"]:r["status"] for r in list_apis()};self.assertEqual(a["hf-inference-providers"],"blocked");self.assertEqual(a["modal-model-apis"],"blocked")
if __name__=="__main__":unittest.main()
