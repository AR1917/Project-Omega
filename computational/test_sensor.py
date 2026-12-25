import unittest
import numpy as np
from sensor import calibrate,color_matrix
class SensorTest(unittest.TestCase):
 def test_dark(self):
  a=np.full((3,3,3),.5); np.testing.assert_allclose(calibrate(a,dark=a*.2),.4)
 def test_flat(self):
  f=np.ones((3,3,3)); f[0]=.5; np.testing.assert_allclose(calibrate(f*.4,flat=f),.4)
 def test_bad(self):
  a=np.ones((3,3,3)); a[1,1]=9; m=np.zeros((3,3),bool); m[1,1]=True; np.testing.assert_allclose(calibrate(a,bad=m),1)
 def test_no_mutation(self):
  a=np.ones((3,3,3)); calibrate(a,dark=a); np.testing.assert_allclose(a,1)
 def test_invalid_flat(self):
  with self.assertRaises(ValueError): calibrate(np.ones((3,3,3)),flat=np.zeros((3,3,3)))
 def test_color(self):
  a=np.ones((3,3,3)); np.testing.assert_allclose(color_matrix(a,np.eye(3)*2),2)
 def test_invalid_matrix(self):
  with self.assertRaises(ValueError): color_matrix(np.ones((3,3,3)),np.eye(2))
