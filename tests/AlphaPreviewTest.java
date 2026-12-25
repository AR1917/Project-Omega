package com.github.ronyx2.omkamera;
import java.util.Arrays;
public class AlphaPreviewTest {
 public static void main(String[] args){
 int[] p=new int[144]; Arrays.fill(p,0xff000000); AlphaPreview a=AlphaPreview.measure(p,12,12);
 if(a.dark!=1000||a.detail!=0||a.red!=0)throw new AssertionError("black");
 Arrays.fill(p,0xffff0000);a=AlphaPreview.measure(p,12,12);if(a.red!=1000||a.green!=0||a.blue!=0||a.detail!=0)throw new AssertionError("red");
 Arrays.fill(p,0xffffffff);a=AlphaPreview.measure(p,12,12);if(a.red!=1000||a.green!=1000||a.blue!=1000||a.dark!=0)throw new AssertionError("white");
 for(int y=0;y<12;y++)for(int x=0;x<12;x++)p[y*12+x]=(x+y)%2==0?0xffffffff:0xff000000;
 if(AlphaPreview.measure(p,12,12).detail<=0)throw new AssertionError("texture");
 try{AlphaPreview.measure(p,3,3);throw new AssertionError("invalid");}catch(IllegalArgumentException expected){}
 System.out.println("5 preview test cases passed");
 }
}
