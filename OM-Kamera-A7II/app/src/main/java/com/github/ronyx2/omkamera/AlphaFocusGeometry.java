package com.github.ronyx2.omkamera;
/** Reject malformed scalar rectangles before overlay or movement calculations. */
final class AlphaFocusGeometry {
 static boolean valid(int l,int t,int r,int b){return l>=-1000&&t>=-1000&&r<=1000&&b<=1000&&l<r&&t<b;}
 static boolean point(int x,int y){return x>=-1000&&x<=1000&&y>=-1000&&y<=1000;}
 static int project(int origin,int extent,int scalar){return (int)(origin+((long)scalar+1000)*extent/2000);}
}
