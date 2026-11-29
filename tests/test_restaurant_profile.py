import copy
import json
import unittest
from pathlib import Path
from restaurant_web_audit.contract import validate, InvalidInput
from restaurant_web_audit.evaluate import evaluate

ROOT=Path(__file__).resolve().parents[1]
CATALOG=json.loads((ROOT/"restaurant_web_audit/rules.json").read_text(encoding="utf-8"))
def sample():
    return json.loads((ROOT/"tests/fixtures/restaurant_profile.json").read_text(encoding="utf-8"))
def find(report,rule,subject=None):
    return next(f for f in report["findings"] if f["rule_id"]==rule and f.get("subject")==subject)
def result(o,rule,subject=None):
    return find(evaluate(o,CATALOG),rule,subject)["status"]

class RestaurantTests(unittest.TestCase):
    def test_price_normalization(self):
        o=sample()
        self.assertEqual(result(o,"SCHEMA-03"),"pass")
        o["restaurant_facts"]["price_pair"]["structured"]["amount"]="9000"
        self.assertEqual(result(o,"SCHEMA-03"),"fail")
        report=evaluate(o,CATALOG)
        self.assertEqual(report["ruleset_version"],"0.2.0")
        self.assertEqual(report,evaluate(copy.deepcopy(o),CATALOG))
        serialized=json.dumps(report,ensure_ascii=False)
        self.assertNotIn("９，０００円",serialized)
        self.assertNotIn("8000",serialized)
        self.assertNotIn("9000",serialized)
        self.assertNotIn("https://example.com",serialized)

    def test_ambiguous_price(self):
        for key,value in [("unit","group"),("tax","excluded"),("service_fee","included"),("currency","USD"),("amount","8,000〜10,000円"),("amount","80,00"),("amount","-8000"),("amount","8000.00"),("amount",None),("tax",None)]:
            o=sample()
            o["restaurant_facts"]["price_pair"]["structured"][key]=value
            with self.subTest(key=key,value=value):
                self.assertEqual(result(o,"SCHEMA-03"),"unknown")
        for key,value in [("same_offer",None),("same_offer",False),("same_conditions",False),("structured",None)]:
            o=sample()
            o["restaurant_facts"]["price_pair"][key]=value
            self.assertEqual(result(o,"SCHEMA-03"),"unknown")

    def test_presence_and_scope(self):
        o=sample()
        self.assertEqual(result(o,"REST-05","menu"),"pass")
        self.assertEqual(result(o,"REST-07","tax"),"pass")
        self.assertEqual(result(o,"REST-01","name"),"not_applicable")
        o["restaurant_facts"]["presence"]["tax"]="absent"
        self.assertEqual(result(o,"REST-07","tax"),"fail")
        del o["restaurant_facts"]["presence"]["tax"]
        self.assertEqual(result(o,"REST-07","tax"),"unknown")
        o["page_type"]="restaurant"
        o["restaurant_facts"]["presence"]={"name":"present","address":"present","hours":"absent","reservation":"present"}
        self.assertEqual(result(o,"REST-01","name"),"pass")
        self.assertEqual(result(o,"REST-02","address"),"pass")
        self.assertEqual(result(o,"REST-03","hours"),"fail")
        self.assertEqual(result(o,"REST-04","cuisine"),"unknown")
        self.assertEqual(result(o,"REST-06","reservation"),"pass")
        o["page_type"]="booking_entry"
        o["restaurant_facts"]["presence"]={"party_size":"present","cancellation":"absent"}
        self.assertEqual(result(o,"REST-08","party_size"),"pass")
        self.assertEqual(result(o,"REST-08","cancellation"),"fail")
        self.assertEqual(result(o,"SCHEMA-03"),"not_applicable")
        o["page_type"]="listing"
        self.assertEqual(result(o,"REST-05","menu"),"not_applicable")
        o["page_type"]="menu"
        o["index_intent"]="private"
        self.assertEqual(result(o,"REST-05","menu"),"not_applicable")
        o["index_intent"]="unknown"
        self.assertEqual(result(o,"REST-05","menu"),"unknown")

    def test_missing_and_invalid_facts(self):
        o=sample()
        del o["restaurant_facts"]
        self.assertEqual(result(o,"REST-07","tax"),"unknown")
        self.assertEqual(result(o,"SCHEMA-03"),"unknown")
        for bad in [{"presence":{"name":"bad"}},{"presence":{"name":[]}},{"presence":{"private_data":"present"}},{"price_pair":{"same_offer":1}},{"price_pair":{"visible":{"amount":8000}}},{"price_pair":{"visible":{"amount":"0"*65}}},{"price_pair":{"visible":{"currency":[]}}},{"price_pair":{"visible":{"extra":"x"}}}]:
            o=sample()
            o["restaurant_facts"]=bad
            with self.subTest(bad=bad),self.assertRaises(InvalidInput):
                validate(o)
