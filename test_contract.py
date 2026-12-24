"""Run offline or with SKILLPROOF_BASE_URL pointing at the development service."""
import json
import os
import unittest
from urllib.request import Request, urlopen

from demo import example
from skillproof import evaluate


class ContractTests(unittest.TestCase):
    def test_examples(self):
        base = os.getenv("SKILLPROOF_BASE_URL", "").rstrip("/")
        if base:
            with urlopen(base + "/health", timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.load(response), {"ok": True, "schemaVersion": 1})
        for name in ("orders", "exams"):
            full = example(name + ".result")
            plain = {k: v for k, v in full.items() if k not in ("suggestedRow", "replay")}
            for query, expected in [("", plain), ("?reveal=false", plain), ("?reveal=true", full)]:
                with self.subTest(task=name, query=query):
                    data = example(name)
                    if base:
                        request = Request(base + "/v1/evaluate" + query,
                                          data=json.dumps(data).encode(),
                                          headers={"Content-Type": "application/json"})
                        with urlopen(request, timeout=5) as response:
                            self.assertEqual(response.status, 200)
                            self.assertEqual(response.headers.get_content_type(), "application/json")
                            actual = json.load(response)
                    else:
                        result = evaluate(data, reveal=query.endswith("true")) if query else evaluate(data)
                        actual = json.loads(json.dumps(result))
                    self.assertEqual(actual, expected)
