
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


MAX_REQUEST_SIZE = 5_000_000


def serve(host: str, port: int) -> None:
    engine = AuditEngine(workers=16)

    class Handler(BaseHTTPRequestHandler):

        def log_message(self, format: str, *args: object) -> None:
            print("%s - %s" % (self.address_string(), format % args))

        def send_json(
            self,
            status: int,
            payload: dict[str, object]
        ) -> None:
            body = json.dumps(
                payload,
                ensure_ascii=False
            ).encode("utf-8")

            try:
                self.send_response(status)
                self.send_header(
                    "Content-Type",
                    "application/json; charset=utf-8"
                )
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                # The client disconnected before receiving the response.
                pass

        def do_GET(self) -> None:
            path = urlparse(self.path).path

            if path == "/healthz":
                self.send_json(200, {"status": "ok"})
            else:
                self.send_json(404, {"error": "not found"})

        def do_POST(self) -> None:
            path = urlparse(self.path).path

            if path != "/v1/audit":
                self.send_json(404, {"error": "not found"})
                return

            # Accept JSON requests only.
            if self.headers.get_content_type() != "application/json":
                self.send_json(
                    415,
                    {"error": "Content-Type must be application/json"}
                )
                return

            # Validate Content-Length.
            content_length = self.headers.get("Content-Length")

            if content_length is None:
                self.send_json(
                    411,
                    {"error": "Content-Length header is required"}
                )
                return

            try:
                length = int(content_length)
            except ValueError:
                self.send_json(
                    400,
                    {"error": "invalid Content-Length"}
                )
                return

            if length <= 0:
                self.send_json(
                    400,
                    {"error": "request body must not be empty"}
                )
                return

            if length > MAX_REQUEST_SIZE:
                self.send_json(
                    413,
                    {"error": "request body too large"}
                )
                return

            try:
                body = self.rfile.read(length)

                if len(body) != length:
                    self.send_json(
                        400,
                        {"error": "incomplete request body"}
                    )
                    return

                raw = json.loads(body.decode("utf-8"))

                if not isinstance(raw, dict):
                    raise ValueError("JSON body must be an object")

                call = Call.from_dict(raw)

                result = engine.audit_one(call)

                self.send_json(200, result.to_dict())

            except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
                self.send_json(
                    400,
                    {"error": str(exc)}
                )

            except Exception:
                # Keep internal exception details out of client responses.
                print("Unexpected error while processing audit request")

                self.send_json(
                    500,
                    {"error": "internal server error"}
                )

    server = ThreadingHTTPServer((host, port), Handler)

    print(f"VoxGuard API listening on {host}:{port}")

    try:
        server.serve_forever()
    finally:
        server.server_close()
