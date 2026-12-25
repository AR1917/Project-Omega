package com.github.ronyx2.omkamera;
public class AlphaQualityTest {
 static void check(boolean ok){if(!ok)throw new AssertionError();}
 public static void main(String[] args){
 check(AlphaQuality.floor(24,0)==60);
 check(AlphaQuality.floor(70,0)==160);
 check(AlphaQuality.floor(70,25)==250);
 check(AlphaQuality.floor(Double.NaN,0)==125);
 check(AlphaQuality.advice(null,24).contains("Waiting"));
 check(AlphaQuality.advice(new AlphaPhoto(30,150,2,5),24).contains("HDR"));
 check(!AlphaQuality.advice(new AlphaPhoto(30,150,-1,5),24).contains("HDR"));
 check(AlphaQuality.advice(new AlphaPhoto(0,350,2,5),24).contains("tripod"));
 check(!AlphaQuality.advice(new AlphaPhoto(0,350,25,5),24).contains("tripod"));
 System.out.println("AlphaQuality: 9 checks passed");
 }
}
