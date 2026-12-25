package com.github.ronyx2.omkamera;
public class AlphaReliabilityTest {
 static int n=0; static void check(boolean b){n++;if(!b)throw new AssertionError("check "+n);}
 static class B implements AlphaRestoreGuard.Backend {String v="original";int writes=0;int fault; B(int f){fault=f;} public String read()throws Exception{if(fault==4&&writes==0)throw new Exception();return v;} public void write(String s)throws Exception{writes++;if(fault==2&&writes==2)throw new Exception();v=s;if(fault==1&&writes==1)throw new Exception();if(fault==3&&writes==1)v="wrong";}}
 public static void main(String[] args){
  AlphaPreviewLifecycle p=new AlphaPreviewLifecycle();check(p.accept(0,1)==-1);long a=p.invalidate(true);check(p.accept(a,10)==-1);check(p.accept(a,20)==10);check(p.accept(a,19)==-1);long b=p.invalidate(true);check(p.accept(a,30)==-1);check(p.accept(b,30)==-1);check(p.accept(b,40)==30);p.invalidate(false);check(p.accept(b,50)==-1);
  for(int f=0;f<=4;f++){B x=new B(f);AlphaRestoreGuard.Result r=AlphaRestoreGuard.run(x,"temporary",()->{});check(r.completed==(f==0||f==2));check(r.restored==(f==0||f==1||f==3));}
  B x=new B(0);AlphaRestoreGuard.Result r=AlphaRestoreGuard.run(x,"temporary",()->{throw new java.util.concurrent.TimeoutException();});check(!r.completed&&r.restored);r=AlphaRestoreGuard.run(x,"temporary",()->{throw new java.util.concurrent.CancellationException();});check(!r.completed&&r.restored);
  System.out.println("AlphaReliability: "+n+" checks passed");
 }
}
