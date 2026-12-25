package com.github.ronyx2.omkamera;
/** Host-testable transaction contract; not connected to Sony APIs. */
public final class AlphaRestoreGuard {
 public interface Backend { String read() throws Exception; void write(String value) throws Exception; }
 public interface Work { void run() throws Exception; }
 public static final class Result { public final boolean completed,restored; Result(boolean c,boolean r){completed=c;restored=r;} }
 public static Result run(Backend b,String temporary,Work work){
  String original; try{original=b.read();}catch(Exception e){return new Result(false,false);}
  if(original==null||temporary==null)return new Result(false,false);
  boolean complete=false,restored=false;
  try{b.write(temporary); if(!temporary.equals(b.read()))throw new IllegalStateException("write mismatch"); work.run(); complete=true;}
  catch(Exception e){complete=false;}
  finally{try{b.write(original);}catch(Exception e){/* still verify actual state */} try{restored=original.equals(b.read());}catch(Exception e){restored=false;}}
  return new Result(complete,restored);
 }
}
