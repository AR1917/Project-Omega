package com.github.ronyx2.omkamera;
public class AlphaSprint2Test {
 static int n; static void check(boolean b){n++;if(!b)throw new AssertionError("check "+n);}
 public static class Fixture {static {if(true)throw new AssertionError("initialization");} public int[] frames(int count){return null;}}
 public static void main(String[] args){
  AlphaTimerGate t=new AlphaTimerGate(); long a=t.start();check(t.valid(a));t.cancel();check(!t.consume(a));long b=t.start();check(!t.valid(a));check(t.consume(b));check(!t.consume(b));
  AlphaAfRequest af=new AlphaAfRequest();long old=af.begin();af.cancel();check(!af.accept(old));long newer=af.begin();check(!af.accept(old));check(af.accept(newer));
  AlphaPortraitState p=new AlphaPortraitState();long k=p.start();AlphaSubject.Face f=new AlphaSubject.Face(1,90,0,0,100,100,true),g=new AlphaSubject.Face(1,90,20,0,120,100,true);p.update(k,new AlphaSubject.Face[]{f},100);check(p.get(100).face==f);p.update(k,new AlphaSubject.Face[]{g},200);check(p.get(200).speed==2);p.update(k,new AlphaSubject.Face[]{f},150);check(p.get(200).face==g);check(p.get(951)==null);p.stop();p.update(k,new AlphaSubject.Face[]{f},1000);check(p.get(1000)==null);long k2=p.start();p.update(k,new AlphaSubject.Face[]{f},1000);check(p.get(1000)==null);p.update(k2,new AlphaSubject.Face[]{f},1001);check(p.get(1001).face==f);p.update(k2,null,1002);check(p.get(1002)==null);
  int[] px={0xfff50000,0xff00fe00,0xfffefefe,0xfff40000,0xff000000,0xff00f500,0xff0000fd,0xff000000,0xff000000};AlphaPreview m=AlphaPreview.measure(px,3,3);check(m.anyClip==222);check(m.nearClip==333);check(m.red==111&&m.green==222&&m.blue==111);
  ClassLoader l=AlphaSprint2Test.class.getClassLoader();check(AlphaNativeProbe.method(l,Fixture.class.getName(),"frames","[I","int").equals("declared"));check(AlphaNativeProbe.report(l).contains("preview frames=class missing"));check(AlphaNativeProbe.report(l).contains("split exposure=class missing"));
  System.out.println("AlphaSprint2Test: "+n+" checks passed");
 }
}
