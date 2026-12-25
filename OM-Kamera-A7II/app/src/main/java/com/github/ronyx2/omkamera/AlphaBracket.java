package com.github.ronyx2.omkamera;
import java.util.ArrayList;
final class AlphaBracket {
 static int[] targets(int count,int thirds,boolean minusFirst,int base,int min,int max,double evStep){
  if(count<3||count>9||count%2==0||thirds<1||thirds>9||min>base||max<base||!(evStep>0)||Double.isInfinite(evStep))return new int[0];
  ArrayList<Integer> out=new ArrayList<Integer>();
  for(int i=0;i<count;i++){
   int d=minusFirst?i-count/2:i==0?0:(i%2==1?-(i+1)/2:i/2);
   long t=base+Math.round(d*thirds/3.0/evStep);
   if(t>=min&&t<=max&&!out.contains((int)t))out.add((int)t);
  }
  int[] r=new int[out.size()];for(int i=0;i<r.length;i++)r[i]=out.get(i);return r;
 }
 static boolean confirmed(int expected,int actual){return expected==actual;}
}
