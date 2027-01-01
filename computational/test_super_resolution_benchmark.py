import unittest

from benchmark_super_resolution import run_super_resolution_benchmark


class TestSuperResolutionBenchmark(unittest.TestCase):
    def test_sr_2x_beats_single_bicubic_and_conventional_stack(self):
        report = run_super_resolution_benchmark(seed=505)
        self.assertGreater(report["sr_2x_psnr_db"], report["single_bicubic_psnr_db"])
        self.assertGreater(report["sr_2x_psnr_db"], report["conv_stack_psnr_db"])
        self.assertGreater(report["sr_2x_hf_ratio"], report["single_hf_ratio"])


if __name__ == "__main__":
    unittest.main()
