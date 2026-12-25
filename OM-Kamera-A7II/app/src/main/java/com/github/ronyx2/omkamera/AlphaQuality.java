package com.github.ronyx2.omkamera;
/** Conservative capture advice; never changes exposure or claims RAW clipping. */
final class AlphaQuality {
 static int floor(double focal, int change) {
  return AlphaCapturePlan.shutterFloor(focal,change,false);
 }
 static String advice(AlphaPhoto p,double focal) {
  if(p==null)return "Waiting for preview";
  String speed="Handheld: 1/"+floor(focal,p.change)+" or faster";
  if(p.bright>=20 && p.dark>=100 && p.change>=0 && p.change<8)return "Static HDR: -2/0/+2 EV";
  if(p.bright>=20)return "Check bright areas; "+speed;
  if(p.dark>=300 && p.change>=0 && p.change<8)return "Consider tripod / RAW stack";
  return speed;
 }
}
