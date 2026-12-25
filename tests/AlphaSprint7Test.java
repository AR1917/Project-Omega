package com.github.ronyx2.omkamera;
public class AlphaSprint7Test {
 static int n; static void c(boolean x){if(!x)throw new AssertionError("check "+(n+1));n++;}
 public static void main(String[] a){
 AlphaAfRequest af=new AlphaAfRequest(); Object cam=new Object(); long t=af.begin(cam); c(!af.accept(t));c(af.accept(t,cam));c(!af.accept(t,cam));t=af.begin();c(af.accept(t));
 c(AlphaStackCapture.ready(true,true,true,true,0,"100",30));c(!AlphaStackCapture.ready(true,true,true,true,0,"100",30.01));c(!AlphaStackCapture.ready(true,true,true,true,0,"100",Double.NaN));
 c(AlphaFocusGeometry.valid(-1000,-1000,1000,1000));c(!AlphaFocusGeometry.valid(-1001,0,1,1));c(!AlphaFocusGeometry.valid(0,0,0,1));c(!AlphaFocusGeometry.valid(0,0,1,1001));c(!AlphaFocusGeometry.point(Integer.MAX_VALUE,0));c(AlphaFocusGeometry.point(1000,-1000));c(AlphaFocusGeometry.project(0,1920,0)==960);c(AlphaFocusGeometry.project(0,2000000,1000)==2000000);
 c(RawFile.validDimensions(6048,4024,6000,4000));c(!RawFile.validDimensions(0,4000,6000,4000));c(!RawFile.validDimensions(6048,4024,-1,4000));c(!RawFile.validDimensions(Integer.MAX_VALUE,4024,6000,4000));c(!RawFile.validDimensions(16384,16384,6000,4000));
 String r=AlphaNativeProbe.report(AlphaSprint7Test.class.getClassLoader());c(r.contains("tracking detected=class missing"));c(r.contains("RAW canvas X=class missing"));c(r.contains("RAW CFA=class missing"));
 System.out.println("AlphaSprint7Test: "+n+" checks passed");
 }
}
