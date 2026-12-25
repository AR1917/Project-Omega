package com.github.ronyx2.omkamera;
import java.util.Arrays;
public class AlphaLimitsTest {
    static int n;
    static void check(boolean b){if(!b)throw new AssertionError("test "+n);n++;}
    public static void main(String[] args){
        check(AlphaLimits.supported("ILCE-7M2","4.01"));
        check(!AlphaLimits.supported("ILCE-7SM2","4.01"));
        check(!AlphaLimits.supported("ILCE-7M2","3.01"));
        check(!AlphaLimits.supported(null,null));
        check(AlphaLimits.nearestIso(Arrays.asList(100,200,400,800),640,200,640)==400);
        check(AlphaLimits.nearestIso(Arrays.asList(100,400,800),200,150,300)==-1);
        check(AlphaLimits.nearestIso(Arrays.asList(100,200,400),99,200,400)==200);
        check(AlphaLimits.nearestIso(Arrays.asList(100,200),100,0,200)==-1);
        check(AlphaLimits.zebra(0xffff0000,254));
        check(!AlphaLimits.zebra(0xffff0000,240));
        check(!AlphaLimits.zebra(0xfffdfdfd,254));
        check(AlphaLimits.overlay(0xffffffff,0,0,254,60,0xff00ffff,200)==0xC0FFFFFF);
        check(AlphaLimits.overlay(0xffffffff,3,3,254,60,0xff00ffff,200)==0);
        check(AlphaLimits.overlay(0xff505050,3,3,254,60,0xff00ffff,200)==0xff00ffff);
        System.out.println(n+" assertions passed");
    }
}
