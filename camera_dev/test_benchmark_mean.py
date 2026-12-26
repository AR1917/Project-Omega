import copy
import unittest

from benchmark_mean import GATE_CASES, SAMPLES, check_regressions


class ReplayGateTest(unittest.TestCase):
    def test_complete_matrix_and_dark_burst_limit(self):
        stats = dict(retained=5, peak_dn=0, common_scale_rmse_dn=6.3, spillover_pixels=0)
        report = {'results': [
            dict(source=source, case=case, shape=[4024, 6024], current=dict(stats), sprint21=dict(stats))
            for source in SAMPLES for case in GATE_CASES
        ]}
        check_regressions(report)
        short = copy.deepcopy(report)
        short['results'].pop()
        with self.assertRaisesRegex(ValueError, 'Missing'):
            check_regressions(short)
        for row in report['results']:
            if (row['source'], row['case']) == ('967.arw', 'drift_noise'):
                row['current']['common_scale_rmse_dn'] = 17.65
        with self.assertRaisesRegex(ValueError, '7 DN'):
            check_regressions(report)
