import unittest
import numpy as np
from optics import *
class OpticsTest(unittest.TestCase):
    def test_noise(self): np.testing.assert_allclose(noise_variance([0,1],.1,.01),[.0001,.1001])
    def test_hdr(self):
        a=np.full((2,2,3),.3); r,m=hdr([a,np.minimum(a*4,1)],[1,4],.01,.01); np.testing.assert_allclose(r,a); self.assertTrue(m.all())
    def test_clipped(self):
        r,m=hdr(np.ones((2,2,2,3)),[1,2],.01,.01); self.assertFalse(m.any()); np.testing.assert_allclose(r,1)
    def test_wb(self): np.testing.assert_allclose(white_balance(np.array([[[.2,.4,.8]]]),[.2,.4,.8]),.4)
    def test_ca_identity(self):
        a=np.random.default_rng(1).random((8,8,3)).astype('float32'); np.testing.assert_allclose(lateral_ca(a,1,1),a)
    def test_airy(self): self.assertAlmostEqual(airy_pixels(8),2.44*.55*8/5.97)
    def test_motion(self): self.assertEqual(motion_pixels(100,.01),1)
    def test_invalid(self):
        with self.assertRaises(ValueError): noise_variance(1,-1,0)
