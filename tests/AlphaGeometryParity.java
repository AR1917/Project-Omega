package com.github.ronyx2.omkamera;
public final class AlphaGeometryParity {
 public static void main(String[] a){
  double[] r=AlphaPreviewGeometry.motion(Integer.parseInt(a[0]),Integer.parseInt(a[1]),Integer.parseInt(a[2]),Integer.parseInt(a[3]),Integer.parseInt(a[4]),Integer.parseInt(a[5]),Integer.parseInt(a[6]),Integer.parseInt(a[7]),Double.parseDouble(a[8]),Double.parseDouble(a[9]),Double.parseDouble(a[10]),Double.parseDouble(a[11]),Double.parseDouble(a[12]),true);
  System.out.println(r==null?"invalid":r[0]+" "+r[1]);
 }
}
