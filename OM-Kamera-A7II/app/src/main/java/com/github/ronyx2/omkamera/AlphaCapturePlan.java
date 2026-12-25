package com.github.ronyx2.omkamera;
/** Advisory only: preview changes are not subject velocity or calibrated RAW exposure. */
final class AlphaCapturePlan {
 static int shutterFloor(double focal, int change, boolean action) {
  if(Double.isNaN(focal)||Double.isInfinite(focal)||focal<=0) focal=60;
  double target=Math.max(60,Math.min(2000,2*focal));
  if(action) target=Math.max(target,500);
  else if(change>=20) target=Math.max(target,250);
  int[] steps={60,80,100,125,160,200,250,320,400,500,640,800,1000,1250,1600,2000};
  for(int s:steps)if(s>=target)return s;return 2000;
 }
 static int[] bracket(boolean contrast, int change){return contrast&&change>=0&&change<8?new int[]{-2,0,2}:new int[]{0};}
 static int interval(int elapsed){return Math.max(200,Math.min(1000,Math.max(0,elapsed)*3));}
 static String advice(AlphaPhoto p){if(p==null)return "";return p.change>=20?"Scene changing: consider 1/250+":bracket(p.bracket,p.change).length>1?"Static-looking scene: HDR +/-2 EV":p.advice();}
}
