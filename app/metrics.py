"""Request metrics written in the Prometheus text format by hand.

I did this without the prometheus_client library on purpose, to see what
the format really looks like. It only needs a counter and a histogram.
"""

import threading

# Upper bounds in seconds. 0.3 has to be here because the latency SLO
# is "95% of requests faster than 300ms", and the SLI reads that bucket.
BUCKETS = [0.05, 0.1, 0.3, 0.5, 1.0]


class Metrics:
    def __init__(self):
        # The server handles requests in threads, so updates need a lock.
        self.lock = threading.Lock()
        # Start the SLI series at 0, so the error ratio is 0 and not
        # "no data" before the first failure.
        self.requests = {("/", "200"): 0, ("/", "500"): 0}  # (route, code) -> count
        self.latency = {}  # route -> {"buckets": [...], "sum": s, "count": n}

    def observe(self, route, code, seconds):
        with self.lock:
            key = (route, str(code))
            self.requests[key] = self.requests.get(key, 0) + 1

            if route not in self.latency:
                self.latency[route] = {"buckets": [0] * len(BUCKETS), "sum": 0.0, "count": 0}
            hist = self.latency[route]
            for i, bound in enumerate(BUCKETS):
                if seconds <= bound:
                    hist["buckets"][i] += 1
            hist["sum"] += seconds
            hist["count"] += 1

    def render(self):
        lines = [
            "# HELP http_requests_total Total HTTP requests by route and status code.",
            "# TYPE http_requests_total counter",
        ]
        with self.lock:
            for (route, code), count in sorted(self.requests.items()):
                lines.append(f'http_requests_total{{code="{code}",route="{route}"}} {count}')

            lines.append("# HELP http_request_duration_seconds Time spent handling a request.")
            lines.append("# TYPE http_request_duration_seconds histogram")
            for route, hist in sorted(self.latency.items()):
                # Buckets are cumulative: each one counts everything at or below its bound.
                for bound, count in zip(BUCKETS, hist["buckets"]):
                    lines.append(f'http_request_duration_seconds_bucket{{route="{route}",le="{bound}"}} {count}')
                lines.append(f'http_request_duration_seconds_bucket{{route="{route}",le="+Inf"}} {hist["count"]}')
                lines.append(f'http_request_duration_seconds_sum{{route="{route}"}} {hist["sum"]}')
                lines.append(f'http_request_duration_seconds_count{{route="{route}"}} {hist["count"]}')

        return "\n".join(lines) + "\n"
