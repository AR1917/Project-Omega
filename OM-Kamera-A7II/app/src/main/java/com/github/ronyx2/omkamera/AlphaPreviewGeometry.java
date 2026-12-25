package com.github.ronyx2.omkamera;
/** Pure advisory geometry. Caller must verify preview ROI, orientation and timing. */
public final class AlphaPreviewGeometry {
 public static double[] motion(int pw,int ph,int nw,int nh,int x,int y,int w,int h,
   double dx,double dy,double interval,double exposure,double uncertainty,boolean geometryVerified){
  if(!geometryVerified||pw<=0||ph<=0||nw<=0||nh<=0||x<0||y<0||w<=0||h<=0||((long)x+w)>nw||((long)y+h)>nh)return null;
  for(double z:new double[]{dx,dy,interval,exposure,uncertainty})if((Double.isNaN(z)||Double.isInfinite(z)))return null;
  if(interval<=0||exposure<=0||uncertainty<0||Math.abs(dx)>pw||Math.abs(dy)>ph||uncertainty>Math.hypot(pw,ph))return null;
  double sx=(double)w/pw,sy=(double)h/ph,k=exposure/interval;
  double estimate=Math.hypot(dx*sx,dy*sy)*k, upper=estimate+uncertainty*Math.max(sx,sy)*k;
  return (!Double.isNaN(upper)&&!Double.isInfinite(upper))?new double[]{estimate,upper}:null;
 }
}
