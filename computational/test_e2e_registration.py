import unittest

from benchmark_e2e_registration import run_e2e_registration_benchmark


class TestE2ERegistration(unittest.TestCase):
    def test_100_randomized_cases_and_baseline_comparison(self):
        report = run_e2e_registration_benchmark(n_cases=100, seed=303)
        self.assertEqual(report["n_cases"], 100)
        self.assertTrue(report["low_texture_rejected"])
        for model in ("translation", "similarity", "affine", "homography"):
            stats = report["models"][model]
            self.assertLessEqual(stats["failure_rate"], 0.15, msg=f"{model} failure rate too high: {stats}")
            self.assertIsNotNone(stats["median_rms_px"])
            self.assertLess(stats["median_rms_px"], 1.5, msg=f"{model} median RMS too high: {stats}")
            if model in ("similarity", "affine", "homography") and stats["legacy_median_rms_px"] is not None:
                self.assertLess(stats["median_rms_px"], stats["legacy_median_rms_px"])


if __name__ == "__main__":
    unittest.main()
