package com.github.ronyx2.omkamera;
import java.util.*;
/** Experimental host contract; no native writes until a backend is validated. */
final class AlphaMultiRestore {
 interface Backend { String read(String key)throws Exception; void write(String key,String value)throws Exception; }
 static final class Result {final boolean completed,restored; Result(boolean c,boolean r){completed=c;restored=r;}}
 static Result run(Backend b,LinkedHashMap<String,String> requested,AlphaRestoreGuard.Work work){
  if(b==null||requested==null||requested.isEmpty()||work==null)return new Result(false,false);
  LinkedHashMap<String,String> original=new LinkedHashMap<>(), plan=new LinkedHashMap<>(requested);
  try{for(Map.Entry<String,String> e:plan.entrySet()){if(e.getKey()==null||e.getValue()==null)throw new Exception();String v=b.read(e.getKey());if(v==null)throw new Exception();original.put(e.getKey(),v);}}
  catch(Exception e){return new Result(false,false);}
  boolean complete=false,restored=true;
  List<String> attempted=new ArrayList<>();
  try{for(Map.Entry<String,String> e:plan.entrySet()){attempted.add(e.getKey());b.write(e.getKey(),e.getValue());}for(String k:plan.keySet())if(!plan.get(k).equals(b.read(k)))throw new Exception();work.run();complete=true;}
  catch(Exception e){complete=false;}
  finally{List<String> keys=new ArrayList<>(attempted);Collections.reverse(keys);for(String k:keys)try{b.write(k,original.get(k));}catch(Exception e){}for(String k:original.keySet())try{if(!original.get(k).equals(b.read(k)))restored=false;}catch(Exception e){restored=false;}}
  return new Result(complete,restored);
 }
}
