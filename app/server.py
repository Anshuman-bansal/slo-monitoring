"""A tiny web service to put SLOs on. Standard library only.

Routes:
  /         the "real" endpoint, fails on purpose FAIL_RATE of the time
  /healthz  liveness and readiness probe
  /metrics  Prometheus scrape endpoint
"""

import os
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from metrics import Metrics

METRICS = Metrics()

# Only known paths get their own route label. Anything else is "other",
# so a scanner hitting random URLs cannot create thousands of series.
KNOWN_ROUTES = ["/", "/healthz", "/metrics"]


def fail_rate():
    # Read on every request so tests can change it without a restart.
    return float(os.environ.get("FAIL_RATE", "0"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        start = time.perf_counter()
        route = self.path.split("?")[0]
        if route not in KNOWN_ROUTES:
            route = "other"

        if route == "/":
            if random.random() < fail_rate():
                code, body = 500, "simulated failure\n"
            else:
                code, body = 200, "hello\n"
        elif route == "/healthz":
            code, body = 200, "ok\n"
        elif route == "/metrics":
            code, body = 200, METRICS.render()
        else:
            code, body = 404, "not found\n"

        # Record before writing, so the numbers are in place by the time
        # the client has its answer.
        METRICS.observe(route, code, time.perf_counter() - start)

        self.send_response(code)
        if route == "/metrics":
            self.send_header("Content-Type", "text/plain; version=0.0.4")
        else:
            self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, format, *args):
        # Default logging prints every probe and scrape. Too noisy.
        pass


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("", port), Handler)
    print(f"listening on :{port}, FAIL_RATE={fail_rate()}")
    server.serve_forever()


if __name__ == "__main__":
    main()
