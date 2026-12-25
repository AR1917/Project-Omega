package com.github.ronyx2.omkamera;
import java.util.Arrays;
public class AlphaPhotoTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){int[] p=new int[144],q=new int[144];Arrays.fill(p,0xff000000);Arrays.fill(q,0xffffffff);
 AlphaPhoto a=AlphaPhoto.measure(p,12,12,null);check(a.dark==1000&&a.change==-1&&!a.bracket);check(a.detail==0);
 a=AlphaPhoto.measure(q,12,12,p);check(a.bright==1000&&a.change==255&&!a.bracket);
 check(AlphaPhoto.measure(q,12,12,q).change==0);
 for(int i=0;i<72;i++)p[i]=0xffffffff;
 a=AlphaPhoto.measure(p,12,12,null);check(a.bracket&&a.bright==500&&a.dark==500);check(a.advice().equals("Consider HDR bracket"));
 check(AlphaPhoto.measure(p,12,12,new int[1]).change==-1);
 try{AlphaPhoto.measure(p,2,72,null);throw new AssertionError();}catch(IllegalArgumentException expected){}
 System.out.println("8 photo checks passed");}
}
