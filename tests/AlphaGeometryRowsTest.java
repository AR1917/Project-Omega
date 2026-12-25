package com.github.ronyx2.omkamera;
import java.io.*;
import java.util.*;
public class AlphaGeometryRowsTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 static int val(byte[] a,int x,int c){int i=x*6+c*2;return (a[i]&255)|((a[i+1]&255)<<8);}
 static byte[][] run(int w,int h,double d,double r,double b)throws Exception{final byte[][] out=new byte[h][];final int[] n={0};AlphaGeometryRows g=new AlphaGeometryRows(w,h,d,r,b,(a,l)->out[n[0]++]=a.clone());for(int y=0;y<h;y++){byte[] row=new byte[w*6];for(int x=0;x<w;x++)for(int c=0;c<3;c++){int v=1000+x*100+y*200,i=x*6+c*2;row[i]=(byte)v;row[i+1]=(byte)(v>>8);}g.write(row,row.length);}g.finish();check(n[0]==h);return out;}
 public static void main(String[] args)throws Exception{byte[][] a=run(21,31,0,0,0),b=run(21,31,-.2,.02,-.02);for(int y=0;y<31;y++)for(int x=0;x<21;x++)check(val(a[y],x,0)==1000+x*100+y*200);check(val(b[15],10,0)==val(a[15],10,0));check(val(b[0],0,0)>val(a[0],0,0));check(val(b[0],0,0)<val(b[0],0,2));check(val(b[30],20,0)<val(a[30],20,0));check(val(run(1,1,0,0,0)[0],0,0)==1000);try{new AlphaGeometryRows(6000,4000,.25,0,0,(v,n)->{});throw new AssertionError();}catch(IOException expected){}try{new AlphaGeometryRows(4,4,Double.NaN,0,0,(v,n)->{});throw new AssertionError();}catch(IOException expected){}try{new AlphaGeometryRows(4,4,0,0,0,(v,n)->{}).finish();throw new AssertionError();}catch(IOException expected){}System.out.println("AlphaGeometryRows: identity, radial direction, channel separation, center, singleton, budget, invalid and incomplete stream checks passed");}
}
