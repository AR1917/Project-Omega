package com.github.ronyx2.omkamera;
/** Experimental calibrated coordinate transform. Never issues camera commands. */
public final class AlphaEyeTarget {
 static final class Guide {
  final float x, y;
  final boolean eye;

  Guide(float x, float y, boolean eye) {
   this.x = x;
   this.y = y;
   this.eye = eye;
  }
 }

 /** A relative target inside the reported face rectangle. */
 static Guide guide(AlphaPortraitState.Observation observation, long now) {
  if (observation == null || observation.face == null || !observation.face.valid()
          || !AlphaSubject.fresh(now, observation.time)) {
   return null;
  }
  AlphaSubject.Face face = observation.face;
  AlphaSubject.Eye left = face.leftEye, right = face.rightEye;
  if (observation.stable() && face.eyes && now - observation.time <= 150 && left != null && right != null) {
   double width = (double) face.r - face.l, height = (double) face.b - face.t;
   double distance = Math.hypot(((double) left.x - right.x) / width, ((double) left.y - right.y) / height);
   AlphaSubject.Eye target = left.reportedOpen() ? left : right.reportedOpen() ? right : null;
   if (target != null && distance >= 0.10) {
    return new Guide((float) ((target.x - (double) face.l) / width),
            (float) ((target.y - (double) face.t) / height), true);
   }
  }
  return new Guide(0.5f, 0.5f, false);
 }

 public static int[] map(double x,double y,double[] m,int l,int t,int r,int b,boolean calibrated){
  if(!calibrated||m==null||m.length!=6||l>=r||t>=b||!finite(x)||!finite(y))return null;
  for(double v:m)if(!finite(v))return null;
  double det=m[0]*m[4]-m[1]*m[3];
  double norm=Math.max(Math.max(Math.abs(m[0]),Math.abs(m[1])),Math.max(Math.abs(m[3]),Math.abs(m[4])));
  if(!finite(det)||norm==0||Math.abs(det/norm/norm)<1e-9)return null;
  double a=m[0]*x+m[1]*y+m[2],c=m[3]*x+m[4]*y+m[5];
  if(!finite(a)||!finite(c)||a<l||a>r||c<t||c>b)return null;
  return new int[]{(int)Math.round(a),(int)Math.round(c)};
 }
 private static boolean finite(double x){return !Double.isNaN(x)&&!Double.isInfinite(x);}
 public static boolean ready(boolean focused,boolean blinkKnown,boolean blinking,long now,long observed){return focused&&blinkKnown&&!blinking&&AlphaSubject.fresh(now,observed)&&now-observed<=150;}
}
