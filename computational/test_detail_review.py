import unittest
import numpy as np
from detail_review import compare,region,patch_metrics
class ReviewTests(unittest.TestCase):
    def setUp(self):self.a=np.full((20,30,3),10000,np.uint16)
    def test_identity(self):
        r=compare(self.a,self.a);self.assertTrue(r['automatic_accept']);self.assertEqual(r['rmse'],0)
    def test_changed_not_approved(self):
        b=self.a.copy();b[0,0,0]+=1;r=compare(self.a,b);self.assertFalse(r['automatic_accept']);self.assertFalse(r['blocked']);self.assertEqual(r['changed'],1)
    def test_clipping(self):
        b=self.a.copy();b[0,0,0]=65535;b[-1,-1,1]=0;r=compare(self.a,b,3);self.assertTrue(r['blocked']);self.assertEqual(r['new_highlight_clipped'],1);self.assertEqual(r['new_black_clipped'],1)
    def test_existing_clipping(self):
        self.a[0,0]=65535;self.assertFalse(compare(self.a,self.a)['blocked'])
    def test_shape(self):
        with self.assertRaises(ValueError):compare(self.a,self.a[:10])
    def test_region(self):
        np.testing.assert_array_equal(region(self.a,2,3,8,9),self.a[3:12,2:10]);
        with self.assertRaises(ValueError):region(self.a,29,0,2,2)
    def test_patch(self):
        m=patch_metrics(self.a);self.assertLess(m['gradient_rms'],1e-7);b=self.a.copy();b[:,15:]=50000;self.assertGreater(patch_metrics(b)['gradient_rms'],.01)
    def test_tiles(self):
        b=self.a.copy();b[2:]=20000;self.assertEqual(compare(self.a,b,1),compare(self.a,b,256))
