"""Loopback-only interactive demo. Run python -m lab."""
import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from demo import example
from showcase import SCENES, inspect_case

PRESETS = {**SCENES,
    "max": ("orders", 'df.groupby(["channel","buyerId"]).amountFen.max().groupby(level=0).mean()'),
    "mean": ("exams", 'df.groupby("studentId").score.mean().ge(60).mean()'),
    "last": ("exams", 'df.groupby("studentId").score.last().ge(60).mean()')}
ROOT = Path(__file__).parent


def preset(name):
    task, source = PRESETS[name]
    d = example(task)
    if name == "mean":
        d["before"] = [["A", 100], ["A", 100]]
        d["edit"]["row"] = ["A", 0]
    return dict(source=source, columns=d["columns"], rows=d["before"], edit=d["edit"]["row"])


def run(body):
    if not isinstance(body, dict):
        raise ValueError
    name = body["name"]
    task, _ = PRESETS[name]
    d = example(task)
    d["before"], d["edit"]["row"] = body["rows"], body["edit"]
    source = body["source"].replace("\r\n", "\n").replace("\r", "\n")
    result = inspect_case(source, d)
    fix = result.get("repair", {})
    if fix.get("verification", {}).get("status") == "passed":
        if fix.get("scope") == "whole_expression":
            result["patched"] = fix["replacement"]
        else:
            e = result["evidence"]
            lines = source.split("\n")
            def offset(pos):
                return sum(len(line)+1 for line in lines[:pos[0]-1]) + pos[1]
            a, b = offset(e["start"]), offset(e["end"])
            if source[a:b] == e["expression"]:
                result["patched"] = source[:a] + fix["replacement"] + source[b:]
    return result


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, code=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        return self.headers.get("Host") == host and self.headers.get("Origin", "http://"+host) == "http://"+host

    def do_GET(self):
        if not self.local():
            return self.reply({}, 403)
        if self.path == "/cases":
            return self.reply({k: preset(k) for k in PRESETS})
        if self.path in ("/", "/lab.js"):
            js = self.path != "/"
            return self.reply((ROOT / ("lab.js" if js else "lab.html")).read_bytes(),
                              mime="text/javascript" if js else "text/html")
        self.reply({}, 404)

    def do_POST(self):
        if not self.local() or self.path != "/run" or self.headers.get_content_type() != "application/json":
            return self.reply({}, 403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 131072:
                return self.reply({}, 413)
            result = run(json.loads(self.rfile.read(n)))
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return self.reply({"status": "invalid"}, 400)
        self.reply(result)


if __name__ == "__main__":
    from http.server import ThreadingHTTPServer
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        print("http://127.0.0.1:8765  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
