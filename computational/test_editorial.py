import unittest,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageCms
import tifffile
import editorial as e

class EditorialTest(unittest.TestCase):
    def setUp(self):
        self.a=np.random.default_rng(3).integers(1000,64000,(93,80,3),dtype=np.uint16)
    def test_identity(self):
        for p in e.PROFILES:np.testing.assert_array_equal(e.process(self.a,p),self.a)
        np.testing.assert_array_equal(e.process(self.a,strength=1),self.a)
    def test_tile_equivalence(self):
        np.testing.assert_array_equal(e.process(self.a,'Editorial Luxury',1,tile=19),e.process(self.a,'Editorial Luxury',1,tile=200))
    def test_protection(self):
        a=self.a.copy();a[0,0]=[65535,300,200];a[1,1]=0
        b=e.process(a,'Architectural Precision',1);np.testing.assert_array_equal(b[0,0],a[0,0]);np.testing.assert_array_equal(b[1,1],a[1,1]);self.assertEqual(b.shape,a.shape);self.assertEqual(b.dtype,a.dtype)
    def test_no_mutation(self):
        before=self.a.copy();b=e.process(self.a,'Editorial Luxury',1);np.testing.assert_array_equal(before,self.a);self.assertFalse(np.array_equal(b,self.a))
    def test_invalid(self):
        for kw in ({'strength':float('nan')},{'noise':-1},{'tile':0},{'profile':'unknown'}):
            with self.assertRaises(ValueError):e.process(self.a,**kw)
    def test_profile_and_social(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.tif';tifffile.imwrite(p,self.a,photometric='rgb')
            with self.assertRaises(ValueError):e.load_srgb(p)
            tifffile.imwrite(p,self.a,photometric='rgb',iccprofile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes());np.testing.assert_array_equal(e.load_srgb(p),self.a)
            q=Path(d)/'copy.jpg';e.social_copy(self.a,q,40)
            with Image.open(q) as im:self.assertEqual(im.size,(40,46));self.assertTrue(im.info.get('icc_profile'))
            with self.assertRaises(ValueError):e.social_copy(self.a,q,40)
    def test_neutral(self):
        a=np.repeat(self.a[:,:,:1],3,axis=2);b=e.process(a,'Editorial Luxury',1);np.testing.assert_array_equal(b[:,:,0],b[:,:,1]);np.testing.assert_array_equal(b[:,:,1],b[:,:,2])
