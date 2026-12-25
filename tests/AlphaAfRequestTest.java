package com.github.ronyx2.omkamera;
public class AlphaAfRequestTest {
 public static void main(String[] args) {
  AlphaAfRequest a=new AlphaAfRequest(); long x=a.begin();
  check(a.accept(x)); check(!a.accept(x)); x=a.begin(); a.cancel(); check(!a.accept(x));
  x=a.begin(); long y=a.begin(); check(!a.accept(x)); check(a.accept(y));
  System.out.println("AlphaAfRequest: 5 checks passed");
 }
 static void check(boolean b) { if(!b) throw new AssertionError(); }
}
