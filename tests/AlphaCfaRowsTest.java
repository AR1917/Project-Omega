package com.github.ronyx2.omkamera;
import java.util.Arrays;
public class AlphaCfaRowsTest {
 public static void main(String[] args) {
  int[] a={100,0,65535}, d={10,10,0}, c={2,0,-10}, o=new int[3];
  AlphaCfaRows.correct(a,d,c,3,65535,o);
  if(!Arrays.equals(o,new int[]{85,0,65535})) throw new AssertionError();
  if(!Arrays.equals(a,new int[]{100,0,65535})) throw new AssertionError();
  if(AlphaCfaRows.green(100,102,0,200)!=101) throw new AssertionError();
  if(AlphaCfaRows.green(0,200,100,102)!=101) throw new AssertionError();
  if(AlphaCfaRows.green(10,20,30,40)!=25) throw new AssertionError();
  try {AlphaCfaRows.correct(a,d,c,0,65535,a); throw new AssertionError();} catch(IllegalArgumentException expected){}
  System.out.println("AlphaCfaRows: 6 checks passed");
 }
}
