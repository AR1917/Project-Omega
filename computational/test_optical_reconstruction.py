import unittest

from benchmark_optical_reconstruction import run_optical_reconstruction_benchmark


class TestOpticalReconstruction(unittest.TestCase):
    def test_spatially_varying_psf_improves_psnr(self):
        report = run_optical_reconstruction_benchmark(seed=707)
        self.assertGreater(report["reconstructed_psnr_db"], report["obs_psnr_db"])


if __name__ == "__main__":
    unittest.main()
