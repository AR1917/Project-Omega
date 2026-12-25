package com.github.ronyx2.omkamera;
/** Bound decoded preview analysis arrays; not a bound on native JPEG allocation. */
final class AlphaPreviewBudget {
 static boolean allows(int w,int h){return w>0&&h>0&&w<=4096&&h<=4096&&(long)w*h<=1048576;}
 static boolean allowsSource(int w,int h,int sample){return sample==2&&w>0&&h>0&&w<=8192&&h<=8192&&allows((w+1)/2,(h+1)/2);}
 static boolean jpegAllowed(byte[] jpeg){return jpeg!=null&&jpeg.length>0&&jpeg.length<=4194304;}
}
