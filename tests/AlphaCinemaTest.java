package com.github.ronyx2.omkamera;
public class AlphaCinemaTest {
 public static void main(String[] args){
  int[] p=new int[64]; java.util.Arrays.fill(p,0xffffffff);
  int[] w=AlphaCinema.waveform(p,8,8);int n=0;for(int i:w)n+=i;
  check(n==16 && w[0]==4); // four sampled rows at x=0
  check(AlphaCinema.falseColor(0xff000000)==0xff7136b0);
  check(AlphaCinema.falseColor(0xffffffff)==0xffed3939);
  check(AlphaCinema.edge(p,27,8)==0);
  p[28]=0xff000000;check(AlphaCinema.edge(p,27,8)>0);
  check(Math.abs(AlphaCinema.shutter(24,180)-1.0/48)<1e-10);
  check(AlphaCinema.focusStep(5,98,100)==5);
  check(AlphaCinema.focusStep(5,100,100)==0);
  check(java.util.Arrays.equals(AlphaCinema.bracket(14,5,3),new int[]{0,-3,-6}));
  System.out.println("9 cinema assertions passed");
 }
 static void check(boolean b){if(!b)throw new AssertionError();}
}
