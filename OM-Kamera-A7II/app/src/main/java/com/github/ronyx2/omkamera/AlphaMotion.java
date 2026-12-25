package com.github.ronyx2.omkamera;
/** Face-center motion in face widths per second; advisory only. */
public final class AlphaMotion {
 public static double speed(AlphaSubject.Face a,long t,AlphaSubject.Face b,long u){
  if(a==null||b==null||!a.valid()||!b.valid()||a.id<0||a.id!=b.id||t<0||u<=t||u-t>500||u-t<20)return Double.NaN;
  double aw=(double)a.r-a.l,bw=(double)b.r-b.l,ah=(double)a.b-a.t,bh=(double)b.b-b.t;
  // A large scale OR spatial discontinuity can indicate recycled face IDs.
  // Do not turn such a jump into a motion/shutter recommendation.
  if(!sameTrack(a,b))return Double.NaN;
  double w=(aw+bw)/2;
  double dx=((double)b.l+b.r-a.l-a.r)/2,dy=((double)b.t+b.b-a.t-a.b)/2;
  return Math.hypot(dx,dy)/w*1000/(u-t);
 }
 static boolean sameTrack(AlphaSubject.Face a,AlphaSubject.Face b){
  if(a==null||b==null||!a.valid()||!b.valid()||a.id<0||a.id!=b.id)return false;
  double aw=(double)a.r-a.l,bw=(double)b.r-b.l,ah=(double)a.b-a.t,bh=(double)b.b-b.t;
  if(bw/aw<0.5||bw/aw>2||bh/ah<0.5||bh/ah>2)return false;
  double dx=((double)b.l+b.r-a.l-a.r)/2,dy=((double)b.t+b.b-a.t-a.b)/2;
  return Math.abs(dx)<=(aw+bw)*0.375 && Math.abs(dy)<=(ah+bh)*0.375;
 }
 public static double[] predict(AlphaSubject.Face a,long t,AlphaSubject.Face b,long u,int horizon){
  double v=speed(a,t,b,u); if(Double.isNaN(v)||Double.isInfinite(v)||horizon<0||horizon>100)return null;
  double x=((double)b.l+b.r)/2,y=((double)b.t+b.b)/2;
  double k=(double)horizon/(u-t),limit=((double)b.r-b.l)/2;
  return new double[]{x+Math.max(-limit,Math.min(limit,(x-((double)a.l+a.r)/2)*k)),y+Math.max(-limit,Math.min(limit,(y-((double)a.t+a.b)/2)*k))};
 }
}
