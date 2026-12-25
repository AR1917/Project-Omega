import unittest
import numpy as np
import cv2
from reconstruction import *
class ReconstructionTest(unittest.TestCase):
 def test_translation(self):
  a=np.random.default_rng(2).random((128,128,3),dtype=np.float32); b=cv2.warpAffine(a,np.float32([[1,0,2],[0,1,-3]]),(128,128)); s,c=translation(a,b); np.testing.assert_allclose(s,[-2,3],atol=.3); self.assertGreater(c,.35)
 def test_flat_rejected(self):
  with self.assertRaises(ValueError): translation(np.ones((8,8,3)),np.ones((8,8,3)))
 def test_grid(self):
  a=np.random.default_rng(3).random((16,16,3),dtype=np.float32); frames=[a[j::2,i::2] for i,j in [(0,0),(1,0),(0,1),(1,1)]]; b,w=reconstruct(frames,[(0,0),(.5,0),(0,.5),(.5,.5)],[1]*4); np.testing.assert_allclose(a,b); self.assertTrue((w>0).all())
 def test_zero_confidence(self):
  a=np.ones((4,4,3)); b,w=reconstruct([a]*4,[(0,0)]*4,[0]*4); self.assertFalse(w.any()); np.testing.assert_allclose(b,1)
 def test_deconvolution_identity(self):
  a=np.random.default_rng(1).random((8,8,3),dtype=np.float32); np.testing.assert_allclose(deconvolve(a,[[1]]),a,atol=1e-6)
 def test_deconvolution_improves_synthetic(self):
  a=np.zeros((32,32,3),np.float32); a[10:22,10:22]=1; k=np.ones((3,3),np.float32)/9; b=cv2.filter2D(a,-1,k); self.assertLess(np.mean((deconvolve(b,k)-a)**2),np.mean((b-a)**2))
 def test_hdr_motion(self):
  a=np.ones((8,8,3))*.2; b=a*2; b[3,3]=.8; out,s,m=deghost_hdr([a,b],[1,2],.00001,.001); self.assertTrue(m[3,3]); np.testing.assert_allclose(out,a)
 def test_awb(self):
  a=np.ones((8,8,3))*[.45,.5,.55]; b,g=neutral_awb(a); np.testing.assert_allclose(b,.5,atol=1e-6)
 def test_awb_reject(self):
  with self.assertRaises(ValueError): neutral_awb(np.ones((8,8,3))*[.1,.2,.8])
 def test_focus(self):
  d=focus_distances(2,np.inf,24,8); self.assertEqual(d[0],2); self.assertTrue(np.isinf(d[-1])); self.assertTrue((np.diff(d)>0).all())
 def test_focus_budget(self):
  with self.assertRaises(ValueError): focus_distances(.3,10,70,2.8,max_frames=2)
 def test_profile(self):
  p={'lens':'test','samples':[[24,1,1],[70,1.02,.98]]}; np.testing.assert_allclose(profile_scales(p,'test',47),[1.01,.99]);
  with self.assertRaises(ValueError): profile_scales(p,'other',47)
 def test_pipeline_preserves(self):
  a=np.ones((8,8,3),np.float32)*.4; b=process(a,awb=True,psf=[[1]]); np.testing.assert_allclose(b,a); self.assertFalse(np.shares_memory(a,b))
