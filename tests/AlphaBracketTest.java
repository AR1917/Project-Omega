package com.github.ronyx2.omkamera;
import java.util.Arrays;
public class AlphaBracketTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
 check(Arrays.equals(AlphaBracket.targets(3,6,false,0,-15,15,1.0/3),new int[]{0,-6,6}));
 check(Arrays.equals(AlphaBracket.targets(3,6,true,0,-15,15,.5),new int[]{-4,0,4}));
 check(Arrays.equals(AlphaBracket.targets(3,6,false,14,-15,15,1.0/3),new int[]{14,8}));
 check(AlphaBracket.targets(4,3,false,0,-15,15,.5).length==0);
 check(AlphaBracket.targets(3,3,false,0,-15,15,Double.NaN).length==0);
 check(AlphaBracket.targets(3,1,false,0,-15,15,1).length==1);
 check(AlphaBracket.confirmed(2,2));check(!AlphaBracket.confirmed(2,3));
 System.out.println("AlphaBracket: 8 checks passed"); }
}
