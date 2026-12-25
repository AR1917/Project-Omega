package com.github.ronyx2.omkamera;
/** Fixed-exposure RAW stack guard; no camera dependencies. */
final class AlphaStackCapture {
 static boolean countValid(int n){return n==4||n==8||n==16||n==32;}
 static boolean ready(boolean raw, boolean manualExposure, boolean manualFocus, boolean single, int timer, String iso, double shutter){
  if(!raw||!manualExposure||!manualFocus||!single||timer!=0||callbackTimeout(shutter)<0)return false;
  try{return Integer.parseInt(iso)>0;}catch(RuntimeException e){return false;}
 }
 static String signature(String iso,int aperture,float focal){
  try{if(Integer.parseInt(iso)<=0||aperture<=0||!(focal>0)||Float.isInfinite(focal))return null;}catch(RuntimeException e){return null;}
  return iso+"|"+aperture+"|"+Float.floatToIntBits(focal);
 }
 static String lensSignature(String iso,int aperture,long id,int version,String name,String type,int wide,int tele,int observed){
  if(id<=0||version<0||name==null||name.trim().isEmpty()||type==null||type.trim().isEmpty()||wide<=0||tele<wide||observed<wide||observed>tele)return null;
  String exposure=signature(iso,aperture,observed);
  return exposure==null?null:exposure+"|"+observed+"|"+id+"|"+version+"|"+name.length()+":"+name+"|"+type.length()+":"+type+"|"+wide+"|"+tele;
 }
 static long callbackTimeout(double seconds){
  if(!(seconds>0)||seconds>30)return -1;
  return Math.max(60000L,(long)Math.ceil(seconds*2000)+15000L);
 }
 static boolean unchanged(String before,String after,double s,double t){return before!=null&&before.equals(after)&&s>0&&t>0&&!Double.isInfinite(s)&&!Double.isInfinite(t)&&Math.abs(s-t)<=s*0.001;}
}
