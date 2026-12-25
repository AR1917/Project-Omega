package com.github.ronyx2.omkamera;
public class AlphaEyeTargetTest {
 static void c(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] a){double[] m={2,0,-100,0,2,-100};
 c(AlphaEyeTarget.map(50,50,m,-100, -100,100,100,true)[0]==0);
 c(AlphaEyeTarget.map(50,50,m,-100,-100,100,100,false)==null);
 c(AlphaEyeTarget.map(200,50,m,-100,-100,100,100,true)==null);
 c(AlphaEyeTarget.map(Double.NaN,50,m,-100,-100,100,100,true)==null);
 c(AlphaEyeTarget.map(0,0,new double[6],-100,-100,100,100,true)==null);
 c(AlphaEyeTarget.ready(true,true,false,150,0));c(!AlphaEyeTarget.ready(true,true,false,151,0));c(!AlphaEyeTarget.ready(true,false,false,0,0));c(!AlphaEyeTarget.ready(true,true,true,0,0));c(!AlphaEyeTarget.ready(false,true,false,0,0));
 System.out.println("AlphaEyeTarget: 10 checks passed");}
}
