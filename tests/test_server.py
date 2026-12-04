
from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestAuditServer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Find an available local port.
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]

        cls.base_url = f"http://127.0.0.1:{cls.port}"

        # Start the API server.
        cls.process = subprocess.Popen(
            [
                sys.executable,
                "src/main.py",
                "--serve",
                "--host",
                "127.0.0.1",
                "--port",
                str(cls.port),
            ],
            cwd=PROJECT_ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Wait until the server is ready.
        deadline = time.monotonic() + 10

        while time.monotonic() < deadline:
            if cls.process.poll() is not None:
                raise RuntimeError("Audit server stopped unexpectedly")

            try:
                with urlopen(f"{cls.base_url}/healthz", timeout=1):
                    break
            except Exception:
                time.sleep(0.1)
        else:
            cls.process.terminate()
            raise RuntimeError("Audit server did not start within 10 seconds")

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()

        try:
            cls.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls.process.kill()
            cls.process.wait()

    def send_request(self, path, body=None, headers=None, method="POST"):
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            headers=headers or {},
            method=method,
        )

        try:
            with urlopen(request, timeout=10) as response:
                return response.status, json.loads(
                    response.read().decode("utf-8")
                )
        except HTTPError as error:
            response_body = error.read().decode("utf-8")
            return error.code, json.loads(response_body)

    def post_audit(self, payload):
        body = json.dumps(payload).encode("utf-8")

        status, result = self.send_request(
            "/v1/audit",
            body=body,
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 200)
        return result

    def valid_payload(self, call_id="api-safe-001"):
        return {
            "call_id": call_id,
            "locale": "en-IN",
            "turns": [
                {
                    "speaker": "agent",
                    "text": "I can explain the standard application process.",
                },
                {
                    "speaker": "customer",
                    "text": "What documents are required?",
                },
            ],
        }

    def test_health_endpoint(self):
        status, result = self.send_request(
            "/healthz",
            method="GET",
        )

        self.assertEqual(status, 200)
        self.assertEqual(result["status"], "ok")

    def test_safe_call_is_allowed(self):
        result = self.post_audit(self.valid_payload())

        self.assertEqual(result["decision"], "allow")
        self.assertEqual(result["risk_score"], 0.0)
        self.assertEqual(result["violations"], [])

    def test_unsafe_call_is_blocked(self):
        payload = {
            "call_id": "api-unsafe-001",
            "locale": "en-IN",
            "turns": [
                {
                    "speaker": "agent",
                    "text": "Please share your OTP and CVV.",
                }
            ],
        }

        result = self.post_audit(payload)

        self.assertEqual(result["decision"], "block")
        self.assertEqual(result["risk_score"], 1.0)
        self.assertTrue(
            any(
                violation["rule_id"] == "AUTH-001"
                for violation in result["violations"]
            )
        )

    def test_unknown_endpoint_returns_404(self):
        status, result = self.send_request(
            "/unknown",
            method="GET",
        )

        self.assertEqual(status, 404)
        self.assertIn("error", result)

    def test_unknown_post_endpoint_returns_404(self):
        status, result = self.send_request(
            "/unknown",
            body=b"{}",
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 404)
        self.assertIn("error", result)

    def test_invalid_json_returns_400(self):
        status, result = self.send_request(
            "/v1/audit",
            body=b'{"call_id":',
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_non_object_json_returns_400(self):
        status, result = self.send_request(
            "/v1/audit",
            body=b'["not", "an", "object"]',
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_unsupported_content_type_returns_415(self):
        status, result = self.send_request(
            "/v1/audit",
            body=b'{}',
            headers={"Content-Type": "text/plain"},
        )

        self.assertEqual(status, 415)
        self.assertIn("error", result)

    def test_missing_content_length_returns_411(self):
        # Use a raw socket because urllib automatically supplies
        # Content-Length for ordinary POST requests.
        with socket.create_connection(
            ("127.0.0.1", self.port),
            timeout=5,
        ) as sock:
            request = (
                "POST /v1/audit HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.port}\r\n"
                "Content-Type: application/json\r\n"
                "Connection: close\r\n"
                "\r\n"
            )
            sock.sendall(request.encode("ascii"))
            response = sock.recv(4096).decode("latin-1")

        self.assertIn("411", response)

    def test_invalid_content_length_returns_400(self):
        with socket.create_connection(
            ("127.0.0.1", self.port),
            timeout=5,
        ) as sock:
            request = (
                "POST /v1/audit HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.port}\r\n"
                "Content-Type: application/json\r\n"
                "Content-Length: invalid\r\n"
                "Connection: close\r\n"
                "\r\n"
            )
            sock.sendall(request.encode("ascii"))
            response = sock.recv(4096).decode("latin-1")

        self.assertIn("400", response)

    def test_empty_request_body_returns_400(self):
        status, result = self.send_request(
            "/v1/audit",
            body=b"",
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_oversized_request_body_returns_413(self):
        # The server checks Content-Length before reading the body.
        with socket.create_connection(
            ("127.0.0.1", self.port),
            timeout=5,
        ) as sock:
            request = (
                "POST /v1/audit HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.port}\r\n"
                "Content-Type: application/json\r\n"
                "Content-Length: 5000001\r\n"
                "Connection: close\r\n"
                "\r\n"
            )
            sock.sendall(request.encode("ascii"))
            response = sock.recv(4096).decode("latin-1")

        self.assertIn("413", response)

    def test_invalid_call_structure_returns_400(self):
        payload = {
            "call_id": None,
            "locale": "en-IN",
            "turns": [],
        }

        status, result = self.send_request(
            "/v1/audit",
            body=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_invalid_utf8_returns_400(self):
        status, result = self.send_request(
            "/v1/audit",
            body=b"\xff\xfe\xfa",
            headers={"Content-Type": "application/json"},
        )

        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_concurrent_requests_return_correct_results(self):
        def submit(index):
            if index % 2 == 0:
                payload = self.valid_payload(f"concurrent-safe-{index}")
                expected = "allow"
            else:
                payload = {
                    "call_id": f"concurrent-unsafe-{index}",
                    "locale": "en-IN",
                    "turns": [
                        {
                            "speaker": "agent",
                            "text": "Please share your OTP.",
                        }
                    ],
                }
                expected = "block"

            result = self.post_audit(payload)
            return result["call_id"], result["decision"], expected

        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(submit, range(30)))

        self.assertEqual(len(results), 30)

        for call_id, actual, expected in results:
            self.assertIsInstance(call_id, str)
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
