import unittest
import numpy as np
from detail import refine,drizzle
class DetailTest(unittest.TestCase):
 def test_flat(self):
  a=np.ones((8,8,3),np.float32)*.4; np.testing.assert_allclose(refine(a),a)
 def test_edge(self):
  a=np.zeros((16,16,3),np.float32); a[:,8:]=1; b=refine(a); self.assertGreaterEqual(b.min(),0); self.assertLessEqual(b.max(),1)
 def test_invalid(self):
  with self.assertRaises(ValueError): refine(np.zeros((3,3)))
 def test_drizzle(self):
  a=np.random.default_rng(1).random((16,16,3),dtype=np.float32); shifts=[(0,0),(.5,0),(0,.5),(.5,.5)]; frames=[a[j::2,i::2] for i,j in [(0,0),(1,0),(0,1),(1,1)]]; b,m=drizzle(frames,shifts); self.assertTrue(m.all()); np.testing.assert_allclose(a,b)
 def test_missing(self):
  a=np.ones((4,4,3)); b,m=drizzle([a]*4,[(0,0)]*4); self.assertEqual(m.sum(),16)
