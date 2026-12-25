import unittest
import numpy as np
import cv2
from stack import align, merge_tile, sharpness, run
import tempfile, pathlib, tifffile
class Tests(unittest.TestCase):
 def test_noise(self):
  rng=np.random.default_rng(4); a=np.full((64,64,3),.4,np.float32); frames=[a+rng.normal(0,.01,a.shape).astype(np.float32) for _ in range(8)]; self.assertLess(np.std(merge_tile(frames,[0]*8)-a),.005)
 def test_ghost(self):
  a=np.full((8,8,3),.4,np.float32); b=a.copy(); b[2:4]=.8; np.testing.assert_allclose(merge_tile([a,a,b],[0]*3),a)
 def test_hdr(self):
  a=np.full((8,8,3),.4,np.float32); np.testing.assert_allclose(merge_tile([a,a*2],[0,1]),a,atol=1e-6)
 def test_alignment(self):
  rng=np.random.default_rng(8); a=cv2.GaussianBlur(rng.random((128,128,3),dtype=np.float32),(7,7),1); b=cv2.warpAffine(a,np.float32([[1,0,3],[0,1,-2]]),(128,128)); c=align(a,b); self.assertLess(np.mean(abs(c[10:-10,10:-10]-a[10:-10,10:-10])),.015)
 def test_sharpness(self):
  a=np.random.default_rng(1).random((64,64,3),dtype=np.float32); self.assertGreater(sharpness(a),sharpness(cv2.GaussianBlur(a,(9,9),2)))
 def test_pipeline(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d); a=np.random.default_rng(2).integers(1000,50000,(64,64,3),dtype=np.uint16); tifffile.imwrite(p/'a.tif',a); run([str(p/'a.tif')],str(p/'out.tif'),upscale=2,tile=7); self.assertEqual(tifffile.imread(p/'out.tif').shape,(128,128,3))
 def test_invalid(self):
  with self.assertRaises(ValueError): run(['x'],'y',[0,1])
if __name__=='__main__': unittest.main()
