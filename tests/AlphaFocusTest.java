package com.github.ronyx2.omkamera;
public class AlphaFocusTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){int[] p=new int[90*90]; AlphaFocus a=AlphaFocus.measure(p,90,90);check(a.best==-1);check(a.contrast==0);check(a.zones.length==9);
 for(int y=32;y<58;y++)for(int x=32;x<58;x++)p[y*90+x]=(x/3%2==0)?0xffffff:0;
 a=AlphaFocus.measure(p,90,90);check(a.best==4);check(a.contrast>0);check(a.advice().equals("Texture zone 2,2"));
 try{AlphaFocus.measure(p,1,8100);throw new AssertionError();}catch(IllegalArgumentException expected){}
 System.out.println("7 focus checks passed");}
}
