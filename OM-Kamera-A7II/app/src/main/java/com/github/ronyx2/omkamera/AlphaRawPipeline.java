package com.github.ronyx2.omkamera;
import java.util.ArrayList;
import java.util.IdentityHashMap;
/** Experimental adapter contract. No native backend is enabled until ownership and storage are verified. */
final class AlphaRawPipeline<T> {
 enum Mode { NR, HDR }
 interface Backend<T> {
  boolean verified();
  void preserve(T raw) throws Exception;
  void begin(Mode mode) throws Exception;
  void add(T raw, boolean last) throws Exception;
  void developAndStore() throws Exception;
  void close() throws Exception;
 }
 static final class CleanupFailure extends Exception {
  final Exception cleanup;
  CleanupFailure(Exception primary,Exception cleanup){super("RAW operation and cleanup both failed",primary);this.cleanup=cleanup;}
 }
 static <T> void run(Backend<T> b, Mode mode, ArrayList<T> frames) throws Exception {
  if(b==null || mode==null || frames==null || frames.size()<2 || frames.size()>8) throw new IllegalArgumentException();
  ArrayList<T> copy=new ArrayList<>(frames);
  IdentityHashMap<T,Boolean> seen=new IdentityHashMap<>();
  for(T f:copy) if(f==null || seen.put(f,true)!=null) throw new IllegalArgumentException("invalid frame");
  if(!b.verified()) throw new IllegalStateException("native backend unverified");
  Exception failure=null;
  try {
   for(T f:copy) b.preserve(f);
   b.begin(mode);
   for(int i=0;i<copy.size();i++) b.add(copy.get(i),i==copy.size()-1);
   b.developAndStore();
  } catch(Exception e) { failure=e; throw e; }
  finally { try { b.close(); } catch(Exception e) { if(failure!=null) throw new CleanupFailure(failure,e); else throw e; } }
 }
}
