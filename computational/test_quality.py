import unittest
import numpy as np
from quality import combine
class QualityTest(unittest.TestCase):
 def test_hdr(self):
  a=np.full((8,8,3),.2,np.float32); b=a*2
  np.testing.assert_allclose(combine([([a,b],[0,1])]),a,atol=1e-6)
 def test_focus(self):
  a=np.full((8,8,3),.2,np.float32)
  np.testing.assert_allclose(combine([([a],[0]),([a],[0])]),a,atol=1e-6)
 def test_empty(self):
  with self.assertRaises(ValueError): combine([])
 def test_bad_ev(self):
  with self.assertRaises(ValueError): combine([([np.zeros((8,8,3))],[9])])
