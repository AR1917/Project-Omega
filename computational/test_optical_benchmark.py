import unittest
import numpy as np
from optical_benchmark import cross_psf,mtf50
class OpticalBench(unittest.TestCase):
 def test_cross(self):
  a=np.full((7,7),.01);a[3,3]+=.4*.8;a[2,3]+=.02;a[4,3]+=.02;a[3,2]+=.02;a[3,4]+=.02
  w,r=cross_psf(a,.01);self.assertAlmostEqual(w,.05);self.assertAlmostEqual(r,0)
 def test_asymmetric(self):
  a=np.zeros((7,7));a[3,3]=.4;a[3,4]=.2
  with self.assertRaises(ValueError):cross_psf(a,0)
 def test_saturation(self):
  with self.assertRaises(ValueError):cross_psf(np.ones((7,7)),0)
 def test_mtf_blur(self):
  y,x=np.indices((128,128));d=(x-.17*y-50)/np.sqrt(1+.17**2)
  a=lambda s: .5+.4*np.tanh(d/s)
  self.assertGreater(mtf50(a(1.2),.17,50),mtf50(a(2.4),.17,50))
 def test_flat(self):
  with self.assertRaises(ValueError):mtf50(np.ones((128,128)),.17,50)
