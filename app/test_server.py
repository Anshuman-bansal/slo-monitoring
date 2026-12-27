import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import server


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Port 0 lets the OS pick a free port.
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def tearDown(self):
        os.environ.pop("FAIL_RATE", None)

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as err:
            # urllib raises on 4xx and 5xx; the response is inside the error.
            with err:
                return err.code, err.read().decode()

    def test_healthz(self):
        self.assertEqual(self.get("/healthz"), (200, "ok\n"))

    def test_fail_rate_one_always_fails(self):
        os.environ["FAIL_RATE"] = "1"
        status, _ = self.get("/")
        self.assertEqual(status, 500)

    def test_fail_rate_zero_never_fails(self):
        os.environ["FAIL_RATE"] = "0"
        for _ in range(5):
            status, _ = self.get("/")
            self.assertEqual(status, 200)

    def test_unknown_path_is_counted_as_other(self):
        status, _ = self.get("/wp-admin")
        self.assertEqual(status, 404)
        _, body = self.get("/metrics")
        self.assertIn('http_requests_total{code="404",route="other"}', body)


if __name__ == "__main__":
    unittest.main()
