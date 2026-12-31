import unittest

from benchmark_fullres_tiled import run_fullres_benchmark


class TestFullresTiled(unittest.TestCase):
    def test_fullres_24mp_48mp_96mp_tiled(self):
        report = run_fullres_benchmark(h=2000, w=3000)
        self.assertEqual(report["modes"]["24mp_1x"]["shape"], [2000, 3000])
        self.assertEqual(report["modes"]["48mp_1.5x"]["shape"], [3000, 4500])
        self.assertEqual(report["modes"]["96mp_2x"]["shape"], [4000, 6000])
        for m in report["modes"].values():
            self.assertLess(m["runtime_s"], 10.0)


if __name__ == "__main__":
    unittest.main()
