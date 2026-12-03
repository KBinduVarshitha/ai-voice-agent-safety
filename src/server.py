from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

try:
    from .audit import AuditEngine
    from .models import Call
except ImportError:
    from audit import AuditEngine
    from models import Call


def serve(host: str, port: int) -> None:
    engine = AuditEngine(workers=16)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            print("%s - %s" % (self.address_string(), format % args))

        def send_json(self, status: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if urlparse(self.path).path == "/healthz":
                self.send_json(200, {"status": "ok"})
            else:
                self.send_json(404, {"error": "not found"})

        def do_POST(self) -> None:
            if urlparse(self.path).path != "/v1/audit":
                self.send_json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 5_000_000:
                    self.send_json(413, {"error": "request body too large"})
                    return
                raw = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(raw, dict):
                    raise ValueError("JSON body must be an object")
                call = Call.from_dict(raw)
                self.send_json(200, engine.audit_one(call).to_dict())
            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
                self.send_json(400, {"error": str(exc)})

    ThreadingHTTPServer((host, port), Handler).serve_forever()
