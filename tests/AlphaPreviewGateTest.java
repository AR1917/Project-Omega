package com.github.ronyx2.omkamera;
public final class AlphaPreviewGateTest {
 static double[] call(long gen,long prev,long t,long u,long now,boolean geo,boolean timing,boolean track,boolean live,boolean capture){return AlphaPreviewGate.assess(gen,prev,t,u,now,geo,timing,track,live,capture,1000,500,6000,4000,0,0,4000,2000,3,4,.01,1);}
 public static void main(String[] args){
  double[] r=call(1,1,100,140,150,true,true,true,true,false);
  if(r==null||Math.abs(r[0]-5)>1e-9)throw new AssertionError("valid");
  if(call(1,2,100,140,150,true,true,true,true,false)!=null||call(1,1,100,140,700,true,true,true,true,false)!=null||call(1,1,100,140,150,true,false,true,true,false)!=null||call(1,1,100,140,150,true,true,false,true,false)!=null||call(1,1,100,140,150,true,true,true,true,true)!=null||call(1,1,100,110,150,true,true,true,true,false)!=null||call(1,1,100,140,150,false,true,true,true,false)!=null||call(1,1,100,140,150,true,true,true,false,false)!=null)throw new AssertionError("gate");
  System.out.println("AlphaPreviewGateTest: 9 checks passed");
 }
}
