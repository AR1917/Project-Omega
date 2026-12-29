package com.github.ronyx2.omkamera;
import java.util.*;
public class AlphaRawPipelineTest {
 static class B implements AlphaRawPipeline.Backend<Object> {
  String log=""; boolean ok=true, fail=false;
  public boolean verified(){return ok;}
  public void preserve(Object o)throws Exception{log+="p";if(fail)throw new Exception("save");}
  public void begin(AlphaRawPipeline.Mode m){log+=m.name();}
  public void add(Object o,boolean last){log+=last?"L":"a";}
  public void developAndStore(){log+="s";}
  public void close(){log+="c";}
 }
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args)throws Exception{
  ArrayList<Object> f=new ArrayList<>(Arrays.asList(new Object(),new Object()));
  B b=new B(); AlphaRawPipeline.run(b,AlphaRawPipeline.Mode.NR,f);check(b.log.equals("ppNRaLsc"));
  b=new B();AlphaRawPipeline.run(b,AlphaRawPipeline.Mode.HDR,f);check(b.log.equals("ppHDRaLsc"));
  b=new B();b.ok=false;try{AlphaRawPipeline.run(b,AlphaRawPipeline.Mode.NR,f);throw new AssertionError();}catch(IllegalStateException e){check(b.log.isEmpty());check(AlphaRawPipeline.rejectionCode(e).equals("backend_unverified"));}
  b=new B();b.fail=true;try{AlphaRawPipeline.run(b,AlphaRawPipeline.Mode.NR,f);throw new AssertionError();}catch(Exception e){check(b.log.equals("pc"));}
  b=new B();f.set(1,f.get(0));try{AlphaRawPipeline.run(b,AlphaRawPipeline.Mode.NR,f);throw new AssertionError();}catch(IllegalArgumentException e){check(b.log.isEmpty());check(AlphaRawPipeline.rejectionCode(e).equals("duplicate_frame"));}
  System.out.println("AlphaRawPipeline: 7 checks passed");
 }
}
