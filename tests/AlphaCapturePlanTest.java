package com.github.ronyx2.omkamera;
public class AlphaCapturePlanTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
 check(AlphaCapturePlan.shutterFloor(70,0,false)==160);
 check(AlphaCapturePlan.shutterFloor(24,25,false)==250);
 check(AlphaCapturePlan.shutterFloor(24,0,true)==500);
 check(AlphaCapturePlan.shutterFloor(Double.NaN,0,false)==125);
 check(AlphaCapturePlan.bracket(true,2).length==3);
 check(AlphaCapturePlan.bracket(true,-1).length==1);
 check(AlphaCapturePlan.bracket(true,20).length==1);
 check(AlphaCapturePlan.interval(10)==200);
 check(AlphaCapturePlan.interval(200)==600);
 check(AlphaCapturePlan.interval(1000)==1000);
 System.out.println("10 capture planning checks passed");
 }
}
