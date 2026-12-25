package com.github.ronyx2.omkamera;
public class AlphaSprint5Test {
 static int n; static void c(boolean b){if(!b)throw new AssertionError("check "+(n+1));n++;}
 public static void main(String[] args){
  AlphaSubject.Face a=new AlphaSubject.Face(1,90,0,0,100,100,true), b=new AlphaSubject.Face(1,90,10,0,110,100,true), small=new AlphaSubject.Face(1,90,0,0,20,20,true);
  c(AlphaSubject.select(new AlphaSubject.Face[]{a,small},1).id==-1);c(AlphaSubject.select(new AlphaSubject.Face[]{small,a},1).r==100);c(AlphaSubject.select(new AlphaSubject.Face[]{a},1).id==1);
  c(Double.isNaN(AlphaMotion.speed(a,0,small,100)));c(AlphaMotion.predict(a,0,small,100,50)==null);c(AlphaMotion.predict(a,0,b,100,50)!=null);c(Double.isNaN(AlphaMotion.speed(a,0,new AlphaSubject.Face(1,90,0,0,100,10,true),100)));
  c(AlphaEyeTarget.map(0,0,new double[]{1e200,0,0,0,1e200,0},-100,-100,100,100,true)==null);c(AlphaEyeTarget.map(0,0,new double[]{1e8,1e8,0,1e8,1e8+0.001,0},-100,-100,100,100,true)==null);c(AlphaEyeTarget.map(0,0,new double[]{1e-6,0,0,0,1e-6,0},-100,-100,100,100,true)!=null);
  String s=AlphaStackCapture.signature("100",280,24);c(s!=null);c(!s.equals(AlphaStackCapture.signature("100",281,24)));c(!s.equals(AlphaStackCapture.signature("100",280,25)));c(AlphaStackCapture.signature("auto",280,24)==null);c(AlphaStackCapture.signature("100",0,24)==null);c(AlphaStackCapture.signature("100",280,Float.NaN)==null);c(AlphaStackCapture.signature("100",280,Float.POSITIVE_INFINITY)==null);c(AlphaStackCapture.signature("100",280,0)==null);
  String report=AlphaNativeProbe.report(AlphaSprint5Test.class.getClassLoader());for(String key:new String[]{"lens mount=","lens phase sensor=","lens fixed aperture=","lens wide=","lens tele=","RAW store flag=","buffer size=","buffer read=","memory valid="})c(report.contains(key));
  System.out.println("AlphaSprint5Test: "+n+" checks passed");
 }
}
