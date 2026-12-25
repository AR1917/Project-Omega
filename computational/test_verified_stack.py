import numpy as np
from verified_stack import fuse

def test_fallback():
    a=np.ones((32,32,3),np.float32)*.3; b=a.copy(); out,s,n=fuse([a,b]); assert np.array_equal(out,a) and n==1 and np.all(s==1)
def test_identical():
    a=np.random.default_rng(2).random((64,64,3),dtype=np.float32); out,s,n=fuse([a,a.copy()]); assert n==2 and np.allclose(out,a,atol=1e-5)
