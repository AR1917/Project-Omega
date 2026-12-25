package com.github.ronyx2.omkamera;
public class AlphaStackCaptureTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] a){
 check(AlphaStackCapture.countValid(8));check(!AlphaStackCapture.countValid(99));
 check(AlphaStackCapture.ready(true,true,true,true,0,"100",.1));
 check(!AlphaStackCapture.ready(false,true,true,true,0,"100",.1));
 check(!AlphaStackCapture.ready(true,true,true,true,0,"0",.1));
 check(!AlphaStackCapture.ready(true,true,false,true,0,"100",.1));
 check(!AlphaStackCapture.ready(true,true,true,true,0,"100",0));
 check(AlphaStackCapture.unchanged("a","a",.1,.1));
 check(!AlphaStackCapture.unchanged("a","b",.1,.1));
 check(!AlphaStackCapture.unchanged("a","a",.1,.2));
 System.out.println("AlphaStackCapture: 10 checks passed");
 }
}
