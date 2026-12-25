import unittest
import numpy as np
import cv2
from focus_stack import fuse
class FocusStackTest(unittest.TestCase):
    def test_complementary_focus(self):
        rng=np.random.default_rng(3)
        ref=rng.random((96,128,3),dtype=np.float32)
        blur=cv2.GaussianBlur(ref,(0,0),3)
        a=ref.copy(); a[:,64:]=blur[:,64:]
        b=ref.copy(); b[:,:64]=blur[:,:64]
        out=fuse([a,b]); self.assertLess(np.mean((out-ref)**2),min(np.mean((a-ref)**2),np.mean((b-ref)**2))*.2)
    def test_flat(self):
        a=np.ones((12,12,3),np.float32)*.3
        np.testing.assert_allclose(fuse([a,a]),a)
    def test_invalid_border(self):
        a=np.ones((12,12,3),np.float32)*.3; b=a.copy(); b[:3]=np.nan
        np.testing.assert_allclose(fuse([a,b]),a)
    def test_shape(self):
        with self.assertRaises(ValueError): fuse([np.zeros((12,12,3)),np.zeros((8,8,3))])
if __name__=='__main__': unittest.main()
