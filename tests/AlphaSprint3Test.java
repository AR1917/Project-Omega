package com.github.ronyx2.omkamera;
public class AlphaSprint3Test {
 static int n; static void check(boolean b){n++;if(!b)throw new AssertionError("check "+n);}
 public static class Fixture { static {if(true)throw new AssertionError("initialized");} public long offset; public int width; }
 public static void main(String[] a){
  AlphaShutterGate g=new AlphaShutterGate();check(g.receipt()==0);check(!g.accepts(0));g.arm();long first=g.receipt();check(g.accepts(first));g.clear();check(!g.accepts(first));g.arm();long second=g.receipt();check(second!=first);check(!g.accepts(first));check(g.accepts(second));g.clear();check(!g.accepts(second));
  check(AlphaPreviewBudget.allows(1024,1024));check(!AlphaPreviewBudget.allows(1025,1024));check(!AlphaPreviewBudget.allows(Integer.MAX_VALUE,Integer.MAX_VALUE));check(!AlphaPreviewBudget.allows(0,1));check(!AlphaPreviewBudget.allows(4097,1));check(!AlphaPreviewBudget.jpegAllowed(null));check(!AlphaPreviewBudget.jpegAllowed(new byte[0]));check(AlphaPreviewBudget.jpegAllowed(new byte[1]));check(!AlphaPreviewBudget.jpegAllowed(new byte[4194305]));
  int[] p=new int[900];for(int y=0;y<30;y++)for(int x=0;x<30;x++)p[y*30+x]=y%2==0?0xffffff:0;check(AlphaFocusAssist.threshold(p,30,30,20)==52);check(AlphaFocusAssist.threshold(p,30,30,Integer.MAX_VALUE)==Integer.MAX_VALUE);
  check(!AlphaStackCapture.unchanged("100","100",1,Double.POSITIVE_INFINITY));check(!AlphaStackCapture.unchanged("100","100",Double.POSITIVE_INFINITY,1));check(!AlphaStackCapture.unchanged("100","100",1,Double.NaN));check(AlphaStackCapture.unchanged("100","100",1,1.0005));
  ClassLoader l=AlphaSprint3Test.class.getClassLoader();String f=Fixture.class.getName();check(AlphaNativeProbe.field(l,f,"offset","long").equals("declared"));check(AlphaNativeProbe.field(l,f,"width","int").equals("declared"));check(AlphaNativeProbe.field(l,f,"width","long").equals("signature mismatch"));check(AlphaNativeProbe.field(l,f,"missing","int").equals("field missing"));check(AlphaNativeProbe.report(l).contains("RAW unit offset="));
  System.out.println("AlphaSprint3Test: "+n+" checks passed");
 }
}
