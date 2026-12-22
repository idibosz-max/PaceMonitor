import json
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch
import app


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path, expected=200):
        client = HTTPConnection(*self.server.server_address, timeout=3)
        try:
            client.request("GET", path)
            response = client.getresponse()
            self.assertEqual(response.status, expected)
            return response.read().decode()
        finally:
            client.close()

    def test_health(self):
        self.assertEqual(json.loads(self.get("/health"))["status"], "ok")

    def test_pace(self):
        self.assertEqual(json.loads(self.get("/pace?km=5&minutes=25.25"))["pace_per_km"], "5:03")

    def test_invalid(self):
        for q in ("", "km=0", "km=-1", "km=NaN", "km=inf", "km=1&km=2", "km=abc"):
            self.get("/pace?" + q + "&minutes=10", 400)

    def test_unknown(self):
        self.get("/missing", 404)

    def test_internal_failure(self):
        with patch("app.pace", side_effect=RuntimeError("private")):
            self.assertNotIn("private", self.get("/pace", 500))

    def test_metrics(self):
        with app.lock:
            app.counts.clear()
        self.get("/pace?km=1&minutes=4")
        self.get("/pace", 400)
        data = self.get("/metrics")
        self.assertIn('pace_requests_total{route="/pace",status="200"} 1', data)
        self.assertIn('pace_requests_total{route="/pace",status="400"} 1', data)
        self.assertEqual(data, self.get("/metrics"))
