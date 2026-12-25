package com.github.ronyx2.omkamera;
public final class AlphaPreviewGeometryTest {
 public static void main(String[] args){
  double[] r=AlphaPreviewGeometry.motion(1000,500,6000,4000,100,200,4000,2000,3,4,.04,.01,1,true);
  if(r==null||Math.abs(r[0]-5)>1e-9||Math.abs(r[1]-6)>1e-9)throw new AssertionError("ROI scale");
  if(AlphaPreviewGeometry.motion(1000,500,6000,4000,100,200,4000,2000,3,4,.04,.01,1,false)!=null)throw new AssertionError("unverified geometry");
  if(AlphaPreviewGeometry.motion(1000,500,6000,4000,Integer.MAX_VALUE,0,4000,2000,3,4,.04,.01,1,true)!=null)throw new AssertionError("overflow");
  if(AlphaPreviewGeometry.motion(1000,500,6000,4000,0,0,4000,2000,3,4,0,.01,1,true)!=null)throw new AssertionError("timing");
  System.out.println("AlphaPreviewGeometryTest: 4 checks passed");
 }
}
