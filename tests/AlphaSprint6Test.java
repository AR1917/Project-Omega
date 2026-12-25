package com.github.ronyx2.omkamera;
import java.util.*;
public class AlphaSprint6Test {
 static int n; static void check(boolean b){if(!b)throw new AssertionError("check "+(n+1));n++;}
 static String lens(long id,int version,int observed){return AlphaStackCapture.lensSignature("100",280,id,version,"GM II","E",240,700,observed);}
 public static void main(String[] args)throws Exception{
  String a=lens(1,1,350);check(a!=null);check(a.equals(lens(1,1,350)));check(!a.equals(lens(2,1,350)));check(!a.equals(lens(1,2,350)));check(!a.equals(lens(1,1,351)));check(lens(0,1,350)==null);check(lens(1,1,-1)==null);check(lens(1,1,701)==null);check(lens(1,1,239)==null);check(lens(1,-1,350)==null);
  check(AlphaStackCapture.callbackTimeout(Double.NaN)==-1);check(AlphaStackCapture.callbackTimeout(Double.POSITIVE_INFINITY)==-1);check(AlphaStackCapture.callbackTimeout(0)==-1);check(AlphaStackCapture.callbackTimeout(31)==-1);check(AlphaStackCapture.callbackTimeout(0.001)==60000);check(AlphaStackCapture.callbackTimeout(30)==75000);
  AlphaAfRequest af=new AlphaAfRequest();Object c=new Object(),d=new Object();long t=af.begin(c);check(!af.accept(t,d));check(af.accept(t,c));check(!af.accept(t,c));t=af.begin(c);af.cancel();check(!af.accept(t,c));long u=af.begin(d);check(!af.accept(t,d));check(af.accept(u,d));
  final Exception primary=new Exception("preserve"),cleanup=new Exception("close");
  AlphaRawPipeline.Backend<Object> b=new AlphaRawPipeline.Backend<Object>(){public boolean verified(){return true;}public void preserve(Object x)throws Exception{throw primary;}public void begin(AlphaRawPipeline.Mode m){throw new AssertionError();}public void add(Object x,boolean last){throw new AssertionError();}public void developAndStore(){throw new AssertionError();}public void close()throws Exception{throw cleanup;}};
  try{AlphaRawPipeline.run(b,AlphaRawPipeline.Mode.NR,new ArrayList<Object>(Arrays.asList(c,d)));throw new AssertionError();}catch(AlphaRawPipeline.CleanupFailure e){check(e.getCause()==primary);check(e.cleanup==cleanup);}
  check(!AutoCloseable.class.isAssignableFrom(AlphaRawLifecycle.class));
  System.out.println("AlphaSprint6Test: "+n+" checks passed");
 }
}
