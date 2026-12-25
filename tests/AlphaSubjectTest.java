package com.github.ronyx2.omkamera;
public class AlphaSubjectTest {
 static void c(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] a){
 AlphaSubject.Face x=new AlphaSubject.Face(1,80,0,0,10,10,true),y=new AlphaSubject.Face(2,90,0,0,10,10,false),z=new AlphaSubject.Face(3,100,0,0,30,30,false);
 c(AlphaSubject.select(null,-1)==null);c(AlphaSubject.select(new AlphaSubject.Face[]{null},-1)==null);c(AlphaSubject.select(new AlphaSubject.Face[]{x,y},-1)==y);c(AlphaSubject.select(new AlphaSubject.Face[]{x,y},1)==x);c(AlphaSubject.select(new AlphaSubject.Face[]{x,z},1)==z);c(AlphaSubject.select(new AlphaSubject.Face[]{new AlphaSubject.Face(4,100,10,0,0,10,false)},-1)==null);c(AlphaSubject.fresh(750,0));c(!AlphaSubject.fresh(751,0));c(!AlphaSubject.fresh(0,1));c(!AlphaSubject.fresh(0,-1));System.out.println("AlphaSubject: 10 checks passed");
 }
}
