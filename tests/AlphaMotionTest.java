package com.github.ronyx2.omkamera;
public class AlphaMotionTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
 AlphaSubject.Face a=new AlphaSubject.Face(1,90,0,0,100,100,true), b=new AlphaSubject.Face(1,90,10,0,110,100,true);
 check(Math.abs(AlphaMotion.speed(a,0,b,100)-1)<1e-9);
 check(AlphaMotion.speed(a,0,a,100)==0);
 check(Double.isNaN(AlphaMotion.speed(a,0,b,501)));
 check(Double.isNaN(AlphaMotion.speed(a,0,b,0)));
 check(AlphaMotion.predict(a,0,b,100,100)[0]==70);
 check(AlphaMotion.predict(a,0,b,100,101)==null);
 System.out.println("AlphaMotion: 6 checks passed");
 }
}
