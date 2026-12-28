import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from lab import Handler, PRESETS


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(Handler):
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
        cls.base = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)

    def post(self, data, **headers):
        req = Request(self.base+"/run", json.dumps(data).encode(),
                      {"Content-Type": "application/json", **headers})
        with urlopen(req, timeout=10) as res:
            return json.load(res)

    def test_roundtrip(self):
        for path in ("/", "/lab.js"):
            with urlopen(self.base+path, timeout=5) as res:
                self.assertIn(b"scene", res.read())
        with urlopen(self.base+"/cases", timeout=5) as res:
            cases = json.load(res)
        self.assertEqual(set(cases), set(PRESETS))
        for name, data in cases.items():
            data["name"] = name
            result = self.post(data)
            if name == "mean":
                self.assertEqual(result["adaptive"]["minimumRows"], 2)
            v = result["repair"]["verification"]
            if v.get("reason") == "pandas_unavailable":
                self.assertNotIn("patched", result)
                continue
            data["source"] = result["patched"]
            fixed = self.post(data)
            self.assertEqual(fixed["status"], "same_on_input")
            self.assertNotIn("evidence", fixed)
        cases["orders"]["edit"][-1] = 0
        self.assertEqual(self.post(cases["orders"])["status"], "invalid")

    def test_origin(self):
        with self.assertRaises(HTTPError) as err:
            self.post({}, Origin="https://example.org")
        self.assertEqual(err.exception.code, 403)
