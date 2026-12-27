"""Exercise the loopback web app, review model and read-only source boundary."""
from __future__ import annotations

import hashlib
import http.client
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import DATA, ORIGINAL_FIELDS, ReviewApp, make_server  # noqa: E402


def source_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in DATA.glob("*.csv")}


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.original_hashes = source_hashes()
        cls.app = ReviewApp(Path(cls.temp.name) / "review.sqlite3")
        cls.server = make_server(cls.app)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.temp.cleanup()

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read().decode()
        finally:
            conn.close()

    def post(self, **data):
        return self.request("POST", "/decision", urlencode(data),
                            {"Content-Type": "application/x-www-form-urlencoded"})

    def test_dashboard_counts(self):
        status, headers, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("CRM records retained</span><b>733", body)
        self.assertIn("Flagged records</span><b>311", body)
        self.assertIn("Source leads</span><b>700", body)
        self.assertIn("Repeated-email groups</span><b>40", body)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertIn("no-store", headers["Cache-Control"])

    def test_filters(self):
        matches = self.app.filtered(flag="MISSING_EMAIL")
        self.assertEqual(len(matches), 18)
        self.assertEqual(len(self.app.filtered(query="C00007")), 1)
        status, _, body = self.request("GET", "/?flag=MISSING_EMAIL")
        self.assertEqual(status, 200)
        self.assertIn("18 matching records", body)
        status, _, body = self.request("GET", "/?q=Nonexistent")
        self.assertEqual(status, 200)
        self.assertIn("0 matching records", body)

    def test_detail_source_comparison(self):
        status, _, body = self.request("GET", "/record?id=C00007")
        self.assertEqual(status, 200)
        self.assertIn("L0640", body)
        self.assertIn("Patei", body)
        self.assertIn("Patel", body)
        self.assertIn("Last Name Conflict", body)
        self.assertIn("Source comparison", body)

    def test_duplicate_peer_links(self):
        status, _, body = self.request("GET", "/record?id=C00004")
        self.assertEqual(status, 200)
        self.assertIn("Other records with this email", body)
        self.assertIn('/record?id=C00522', body)
        self.assertIn("No merge is implied", body)

    def test_decision_history_and_escaping(self):
        crm_id = "C00016"
        before = len(self.app.history(crm_id))
        status, headers, _ = self.post(id=crm_id, token=self.app.token,
                                       decision="verify", note="<script>confirm evidence</script>")
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/record?id=C00016")
        status, _, _ = self.post(id=crm_id, token=self.app.token, decision="no_action",
                                 note="Second proposed disposition")
        self.assertEqual(status, 303)
        self.assertEqual(len(self.app.history(crm_id)), before+2)
        status, _, body = self.request("GET", "/audit")
        self.assertEqual(status, 200)
        self.assertIn("&lt;script&gt;confirm evidence&lt;/script&gt;", body)
        self.assertNotIn("<script>", body)
        self.assertIn("Second proposed disposition", body)
        self.assertEqual(self.app.latest_decisions()[crm_id]["decision"], "no_action")
        self.assertIn(crm_id, {r["crm_id"] for r in self.app.filtered(state="reviewed")})
        self.assertEqual(source_hashes(), self.original_hashes)

    def test_forbidden_and_invalid_requests(self):
        crm_id = "C00004"
        count = len(self.app.history(crm_id))
        self.assertEqual(self.post(id=crm_id, token="fake", decision="verify", note="x")[0], 403)
        self.assertEqual(self.post(id=crm_id, token=self.app.token, decision="delete", note="x")[0], 400)
        self.assertEqual(self.post(id=crm_id, token=self.app.token, decision="verify", note="")[0], 400)
        self.assertEqual(self.post(id="unknown", token=self.app.token, decision="verify", note="x")[0], 404)
        self.assertEqual(self.request("GET", "/", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/../../etc/passwd")[0], 404)
        self.assertEqual(self.request("GET", "/record?id=unknown")[0], 404)
        self.assertEqual(len(self.app.history(crm_id)), count)

    def test_malformed_request_target(self):
        for target in ("http://[bad", "http://example.com/record?id=C00001"):
            status, _, body = self.request("GET", target, headers={"Host": f"127.0.0.1:{self.port}"})
            self.assertEqual(status, 400)
            self.assertIn("Invalid request target.", body)
        self.assertEqual(self.request("GET", "/record?id=C00001")[0], 200)

    def test_review_notes_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.sqlite3"
            first = ReviewApp(path)
            first.log("C00001", "verify", "Check source")
            second = ReviewApp(path)
            self.assertEqual(second.history("C00001")[0]["note"], "Check source")
            self.assertEqual(source_hashes(), self.original_hashes)


if __name__ == "__main__":
    unittest.main()
