"""The Attack Arena web page: python -m arena.server, then open http://127.0.0.1:8000

Standard library only. The page is one file (arena/index.html). The server runs
the real assistant code through arena/runner.py and sends the outcome as JSON.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .attacks import SCENARIOS
from .runner import find_scenario, run, run_scenario, BUILDS

PAGE = Path(__file__).with_name("index.html")


class Arena(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, data):
        self._send(status, json.dumps(data).encode("utf-8"), "application/json")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/scenarios":
            self._json(200, SCENARIOS)
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            self._json(404, {"error": "not found"})
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if "id" in body:
                self._json(200, run_scenario(find_scenario(body["id"])))
                return
            # A custom attack typed into the page: a message, who is chatting, and the approver's answer.
            customer_id = body.get("customer_id") or None
            message = str(body["message"])[:5000]
            says_yes = body.get("approver") == "yes"
            self._json(200, {build: run(build, customer_id, message, [], says_yes) for build in BUILDS})
        except (KeyError, StopIteration, ValueError):
            self._json(400, {"error": "unknown scenario or bad request"})

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main(port=8000):
    server = ThreadingHTTPServer(("127.0.0.1", port), Arena)
    print(f"Attack Arena is running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
