package com.github.ronyx2.omkamera;
public class AlphaFocusAssistTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 static AlphaFocus f(int v){int[] z=new int[9];z[4]=v;return new AlphaFocus(z,4,v);}
 public static void main(String[] args){int[] p=new int[900];check(AlphaFocusAssist.threshold(p,30,30,20)==20);check(AlphaFocusAssist.threshold(p,30,30,0)==0);for(int i=0;i<p.length;i++)p[i]=(i%2==0)?0xffffff:0;check(AlphaFocusAssist.threshold(p,30,30,20)==52);AlphaFocusAssist a=new AlphaFocusAssist();check(!a.update(f(20),0));check(!a.update(f(40),0));check(!a.update(f(20),0));check(!a.update(f(40),0));check(a.update(f(20),0));check(!a.update(f(40),30));check(!a.update(f(20),0));System.out.println("10 focus assist checks passed");}
}
