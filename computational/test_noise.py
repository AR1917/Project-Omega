import unittest
import numpy as np
from noise import weighted_stack
class NoiseTests(unittest.TestCase):
 def test_weights(self):
  a=np.full((4,4,3),.4); np.testing.assert_allclose(weighted_stack([a,a+.02],[.0001,.0004]),.404,atol=1e-6)
 def test_ghost(self):
  a=np.full((4,4,3),.4); np.testing.assert_allclose(weighted_stack([a,a,a+.5],[.0001]*3),a)
 def test_missing(self):
  a=np.full((4,4,3),.4); b=a.copy(); b[0]=np.nan; np.testing.assert_allclose(weighted_stack([a,b],[.001]*2),a)
 def test_invalid(self):
  with self.assertRaises(ValueError): weighted_stack([np.zeros((2,2,3))],[0])
