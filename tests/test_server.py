
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import unittest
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
                    return
            except Exception:
                time.sleep(0.1)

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

    def post_audit(self, payload):
        body = json.dumps(payload).encode("utf-8")

        request = Request(
            f"{self.base_url}/v1/audit",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))

    def test_health_endpoint(self):
        with urlopen(f"{self.base_url}/healthz", timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))

        self.assertEqual(response.status, 200)
        self.assertEqual(result["status"], "ok")

    def test_safe_call_is_allowed(self):
        payload = {
            "call_id": "api-safe-001",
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

        result = self.post_audit(payload)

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
        request = Request(
            f"{self.base_url}/unknown",
            method="GET",
        )

        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=5)

        self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
