import unittest

from benchmark_parallax_motion import run_parallax_motion_benchmark


class TestParallaxMotion(unittest.TestCase):
    def test_parallax_and_moving_subject_detection(self):
        report = run_parallax_motion_benchmark(seed=404)
        self.assertLess(report["false_rejection_rate"], 0.25)
        self.assertLess(report["missed_motion_rate"], 0.35)
        self.assertGreater(report["bg_confidence_mean"], report["anomaly_confidence_mean"])


if __name__ == "__main__":
    unittest.main()
