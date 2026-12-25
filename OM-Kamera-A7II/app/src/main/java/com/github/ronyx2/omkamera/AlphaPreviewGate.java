package com.github.ronyx2.omkamera;
/** Host-testable advisory gate; no camera API calls. Timestamps must be sensor-frame monotonic milliseconds. */
public final class AlphaPreviewGate {
 public static double[] assess(long generation,long previousGeneration,long previousMs,long currentMs,long nowMs,
   boolean geometryVerified,boolean sensorTimingVerified,boolean trackingVerified,boolean live,boolean capturing,
   int pw,int ph,int nw,int nh,int x,int y,int w,int h,double dx,double dy,double exposure,double uncertainty){
  if(!geometryVerified||!sensorTimingVerified||!trackingVerified||!live||capturing||generation<0||generation!=previousGeneration||previousMs<0||currentMs<=previousMs||nowMs<currentMs||nowMs-currentMs>500||currentMs-previousMs<20||currentMs-previousMs>500)return null;
  return AlphaPreviewGeometry.motion(pw,ph,nw,nh,x,y,w,h,dx,dy,(currentMs-previousMs)/1000.0,exposure,uncertainty,true);
 }
}
