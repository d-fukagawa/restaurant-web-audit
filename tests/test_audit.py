import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from restaurant_web_audit.contract import InvalidInput, load_bytes, validate, MAX_INPUT
from restaurant_web_audit.evaluate import evaluate, RULE_IDS
from restaurant_web_audit.robots import allowed

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/restaurant.json"
CATALOG = json.loads((ROOT / "restaurant_web_audit/rules.json").read_text(encoding="utf-8"))

def sample():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))

def find(report, rule, subject=None):
    return next(x for x in report["findings"] if x["rule_id"] == rule and x.get("subject") == subject)

class AuditTests(unittest.TestCase):
    def test_reproducibility_and_catalog(self):
        o = sample()
        a = evaluate(o,CATALOG)
        self.assertEqual(a,evaluate(copy.deepcopy(o),CATALOG))
        self.assertEqual(set(CATALOG),RULE_IDS)
        for rule in ("HTTP-01","IDX-01","IDX-02","HTML-01","SCHEMA-01"):
            self.assertEqual(find(a,rule)["status"],"pass",rule)
        for bot in ("googlebot","oai-searchbot","gptbot"):
            self.assertEqual(find(a,"ROB-01",bot)["status"],"pass")
        self.assertNotIn("https://example.com",json.dumps(a))
        self.assertNotIn("架空のレストラン",json.dumps(a,ensure_ascii=False))
        self.assertEqual(find(a,"ROB-01","claudebot")["status"],"unknown")

    def test_missing_and_private(self):
        o = sample()
        for k in ("html","headers","status","robots"):
            del o[k]
        a = evaluate(o,CATALOG)
        for rule in ("HTTP-01","IDX-01","IDX-02","HTML-01","SCHEMA-01"):
            self.assertEqual(find(a,rule)["status"],"unknown")
        o["index_intent"] = "private"
        self.assertEqual(find(evaluate(o,CATALOG),"IDX-01")["status"],"not_applicable")

    def test_conflicts(self):
        o=sample()
        o["headers"]={"x-robots-tag":"noindex","link":'<https://example.com/other>; rel="canonical"'}
        a=evaluate(o,CATALOG)
        self.assertEqual(find(a,"IDX-01")["status"],"fail")
        self.assertEqual(find(a,"IDX-02")["status"],"fail")
        o["headers"]={"x-robots-tag":"googlebot: noindex"}
        self.assertEqual(find(evaluate(o,CATALOG),"IDX-01")["status"],"unknown")

    def test_body_robots_and_inert_template(self):
        o = sample()
        o["html"] = '<html><head><title>架空</title></head><body><meta name="robots" content="noindex"><h1>架空</h1></body></html>'
        self.assertEqual(find(evaluate(o,CATALOG),"IDX-01")["status"],"fail")
        o["html"] = '<html><head><title>架空</title></head><body><template><h1>架空</h1></template></body></html>'
        self.assertEqual(find(evaluate(o,CATALOG),"HTML-01")["status"],"fail")

    def test_malformed_jsonld(self):
        o=sample()
        o["html"]='<html><head><script type="application/ld+json">{bad}</script></head></html>'
        self.assertEqual(find(evaluate(o,CATALOG),"SCHEMA-01")["status"],"fail")
        o["html"]='<html><head><script type="application/ld+json">{'
        self.assertEqual(find(evaluate(o,CATALOG),"SCHEMA-01")["status"],"unknown")
        o["html"]='<html><head></head><body></body></html>'
        self.assertEqual(find(evaluate(o,CATALOG),"SCHEMA-01")["status"],"not_applicable")

    def test_invalid_input(self):
        for k,v in [("schema_version",True),("status",True),("observed_at","2026-02-30T00:00:00Z"),("page_url","https://user:pass@example.com/"),("headers",{"authorization":"fake"}),("unknown",1),("restaurant_facts",{"unknown":1})]:
            o=sample()
            o[k]=v
            with self.subTest(k=k),self.assertRaises(InvalidInput):
                validate(o)
        for data in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}',b'\xff',b' '* (MAX_INPUT+1), b'['*40+b'0'+b']'*40):
            with self.assertRaises(InvalidInput):
                load_bytes(data)

    def test_robots_matching(self):
        def check(body,path="/shops/sample",bot="googlebot"):
            return allowed({"status":200,"body":body},"https://example.com"+path,bot)
        self.assertTrue(check("User-agent: Googlebot\nUser-agent: GPTBot\nDisallow: /\nAllow: /shops/"))
        self.assertTrue(check("User-agent: Googlebot\nUser-agent: GPTBot\nDisallow: /\nAllow: /shops/",bot="gptbot"))
        self.assertTrue(check("User-agent: *\nDisallow: /shops/\nAllow: /shops/"))
        self.assertFalse(check("User-agent: *\nDisallow: /shops/*$"))
        self.assertFalse(check("User-agent: Googlebot\nDisallow: /shops/\nUser-agent: Googlebot\nAllow: /else"))
        self.assertIsNone(check("User-agent: *\nDisallow: /%E3"))
        self.assertIsNone(check("User-agent: *\nDisallow: /",path="/%E3"))
        self.assertIsNone(allowed({"status":503,"body":""},"https://example.com/","googlebot"))

    def test_cli(self):
        command=[sys.executable,"-m","restaurant_web_audit"]
        a=subprocess.run(command+[str(FIXTURE)],cwd=ROOT,capture_output=True,check=True)
        self.assertEqual(json.loads(a.stdout)["schema_version"],1)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"synthetic-secret-marker.json"
            p.write_text('{"invalid":"synthetic-secret-marker"}',encoding="utf-8")
            b=subprocess.run(command+[str(p)],cwd=ROOT,capture_output=True)
            self.assertEqual(b.returncode,2)
            self.assertEqual(b.stdout,b"")
            self.assertNotIn(b"synthetic-secret-marker",b.stderr)

if __name__=="__main__":
    unittest.main()
