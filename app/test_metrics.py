import unittest

from metrics import Metrics


class MetricsTest(unittest.TestCase):
    def test_counter_has_route_and_code_labels(self):
        m = Metrics()
        m.observe("/", 200, 0.01)
        m.observe("/", 200, 0.02)
        m.observe("/", 500, 0.01)
        out = m.render()
        self.assertIn('http_requests_total{code="200",route="/"} 2', out)
        self.assertIn('http_requests_total{code="500",route="/"} 1', out)

    def test_histogram_buckets_are_cumulative(self):
        m = Metrics()
        m.observe("/", 200, 0.04)  # fits every bucket
        m.observe("/", 200, 0.2)  # 0.3 and up
        m.observe("/", 200, 2.0)  # only +Inf
        out = m.render()
        self.assertIn('http_request_duration_seconds_bucket{route="/",le="0.05"} 1', out)
        self.assertIn('http_request_duration_seconds_bucket{route="/",le="0.1"} 1', out)
        self.assertIn('http_request_duration_seconds_bucket{route="/",le="0.3"} 2', out)
        self.assertIn('http_request_duration_seconds_bucket{route="/",le="1.0"} 2', out)
        self.assertIn('http_request_duration_seconds_bucket{route="/",le="+Inf"} 3', out)
        self.assertIn('http_request_duration_seconds_count{route="/"} 3', out)

    def test_sum_adds_up_durations(self):
        m = Metrics()
        m.observe("/healthz", 200, 0.25)
        m.observe("/healthz", 200, 0.5)
        self.assertIn('http_request_duration_seconds_sum{route="/healthz"} 0.75', m.render())

    def test_sli_series_start_at_zero(self):
        out = Metrics().render()
        self.assertIn('http_requests_total{code="200",route="/"} 0', out)
        self.assertIn('http_requests_total{code="500",route="/"} 0', out)

    def test_help_and_type_lines(self):
        out = Metrics().render()
        self.assertIn("# TYPE http_requests_total counter", out)
        self.assertIn("# TYPE http_request_duration_seconds histogram", out)
        self.assertTrue(out.endswith("\n"))


if __name__ == "__main__":
    unittest.main()
