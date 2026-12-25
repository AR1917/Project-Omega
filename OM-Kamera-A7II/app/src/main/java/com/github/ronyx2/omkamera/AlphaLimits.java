package com.github.ronyx2.omkamera;

import java.util.List;

/** Pure JVM algorithms; no camera calls. ILCE-7M2 edition. */
final class AlphaLimits {
    static boolean supported(String model,String version) {
        return "ILCE-7M2".equals(model) && "4.01".equals(version);
    }
    /** Never select a camera ISO outside the user's configured bounds. -1 means no eligible value. */
    static int nearestIso(List<Integer> steps,int target,int min,int max) {
        if (min<=0 || max<min || target<=0) return -1;
        int best=-1; double distance=Double.POSITIVE_INFINITY;
        for (int s:steps) {
            if (s<min || s>max) continue;
            double d=Math.abs(Math.log(s)-Math.log(target));
            if (d<distance || (d==distance && s<best)) {best=s;distance=d;}
        }
        return best;
    }
    static int luma(int c) {
        return (((c >> 16) & 255)*77+((c >> 8)&255)*150+(c&255)*29)>>8;
    }
    static boolean zebra(int c,int threshold) {
        if (threshold<=0) return false;
        // Special high-threshold mode: any preview RGB channel near saturation.
        if (threshold==254) return Math.max((c>>16)&255, Math.max((c>>8)&255,c&255))>=254;
        return luma(c)>=threshold;
    }
    static int overlay(int c,int x,int y,int zebra,int peak,int peakColor,int gradient) {
        // Zebra gets priority at warned pixels, even between stripes; peaking cannot hide clipping.
        if (zebra(c,zebra)) return ((x+y)&6)<3 ? 0xC0FFFFFF : 0;
        return peak>0 && gradient>peak ? peakColor : 0;
    }
}
