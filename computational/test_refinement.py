import unittest
import numpy as np
from refinement import *
class RefinementTest(unittest.TestCase):
 def test_tile_equivalence(self):
  a=np.random.default_rng(1).random((35,23,3),dtype=np.float32); np.testing.assert_allclose(tiled(a,denoise,rows=7,halo=3),denoise(a),atol=1e-6)
 def test_tile_no_alias(self):
  a=np.ones((8,8,3),np.float32)
  with self.assertRaises(ValueError): tiled(a,denoise,out=a)
 def test_pattern(self):
  a=np.ones((4,5))*10; np.testing.assert_allclose(pattern_correct(a,np.ones_like(a),np.ones(4),np.ones(5)),7)
 def test_highlight(self):
  a=np.ones((4,4,3),np.float32)*[1,.6,.6]; b,m=recover_highlights(a,[2,1,1]); np.testing.assert_allclose(b,[1.2,.6,.6]*np.ones_like(a),atol=1e-6); self.assertTrue(m[...,0].all())
 def test_all_clipped(self):
  a=np.ones((4,4,3)); b,m=recover_highlights(a,[1,1,1]); np.testing.assert_allclose(b,a); self.assertFalse(m.any())
 def test_lens_identity(self):
  a=np.random.default_rng(2).random((9,11,3),dtype=np.float32); b,m=lens_correct(a); np.testing.assert_allclose(b,a); self.assertTrue(m.all())
 def test_vignette(self):
  a=np.ones((9,11,3),np.float32); b,m=lens_correct(a,v1=.2); self.assertAlmostEqual(float(b[0,0,0]),1.2,places=5)
 def test_focus_constant(self):
  a=np.ones((8,8,3),np.float32); b,l=focus_refine([a,a]); np.testing.assert_allclose(b,a); self.assertFalse(l.any())
 def test_denoise(self):
  a=np.ones((40,40,3),np.float32)*.5; b=a+np.random.default_rng(3).normal(0,.01,a.shape).astype(np.float32); self.assertLess(np.mean((denoise(b)-a)**2),np.mean((b-a)**2))
