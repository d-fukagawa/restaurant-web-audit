import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from restaurant_web_audit.prepare import prepare
from restaurant_web_audit.contract import load_bytes, InvalidInput

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"tests/fixtures/restaurant.json"

class PrepareTests(unittest.TestCase):
    def test_round_trip(self):
        o=json.loads(FIXTURE.read_text(encoding="utf-8"))
        original=json.loads(json.dumps(o))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/"page.html").write_text(o.pop("html"),encoding="utf-8")
            (root/"robots.txt").write_text(o["robots"].pop("body"),encoding="utf-8")
            (root/"meta.json").write_text(json.dumps(o),encoding="utf-8")
            data=prepare(root/"meta.json",root/"page.html",root/"robots.txt")
            self.assertEqual(load_bytes(data),original)

    def test_invalid_and_size(self):
        o=json.loads(FIXTURE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            meta=root/"meta.json"
            html=root/"page.html"
            html.write_bytes(b"x"*(1024*1024+1))
            meta.write_text(json.dumps(o),encoding="utf-8")
            with self.assertRaises(InvalidInput):
                prepare(meta,html)
            del o["html"]
            meta.write_text(json.dumps(o),encoding="utf-8")
            with self.assertRaises(InvalidInput):
                prepare(meta,html)
            html.write_bytes(b"\xff")
            with self.assertRaises(UnicodeError):
                prepare(meta,html)

    def test_no_path_from_metadata_and_error_redaction(self):
        o=json.loads(FIXTURE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            meta=root/"synthetic-marker.json"
            o["html_path"]="synthetic-marker"
            meta.write_text(json.dumps(o),encoding="utf-8")
            r=subprocess.run([sys.executable,"-m","restaurant_web_audit.prepare",str(meta)],cwd=ROOT,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertEqual(r.stdout,b"")
            self.assertNotIn(b"synthetic-marker",r.stderr)
