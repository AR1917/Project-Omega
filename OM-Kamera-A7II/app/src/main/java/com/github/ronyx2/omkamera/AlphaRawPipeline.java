package com.github.ronyx2.omkamera;
import java.util.ArrayList;
import java.util.IdentityHashMap;
/** Experimental adapter contract. No native backend is enabled until ownership and storage are verified. */
final class AlphaRawPipeline<T> {
 enum Mode { NR, HDR }
 // Schema 1 reason identifiers are shared with desktop guarded_stack reviews.
 enum RejectionReason {
  INVALID_FRAME, DUPLICATE_FRAME, BACKEND_UNVERIFIED, PROCESSING_FAILED, CLEANUP_FAILED;
  String code(){return name().toLowerCase(java.util.Locale.ROOT);}
 }
 private static final class InvalidInput extends IllegalArgumentException {
  final RejectionReason reason;
  InvalidInput(RejectionReason reason){super(reason.code());this.reason=reason;}
 }
 private static final class UnverifiedBackend extends IllegalStateException {
  UnverifiedBackend(){super("native backend unverified");}
 }
 static String rejectionCode(Exception failure) {
  if(failure instanceof InvalidInput)return ((InvalidInput)failure).reason.code();
  if(failure instanceof UnverifiedBackend)return RejectionReason.BACKEND_UNVERIFIED.code();
  if(failure instanceof CleanupFailure)return RejectionReason.CLEANUP_FAILED.code();
  return RejectionReason.PROCESSING_FAILED.code();
 }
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
  if(b==null || mode==null || frames==null || frames.size()<2 || frames.size()>8) throw new InvalidInput(RejectionReason.INVALID_FRAME);
  ArrayList<T> copy=new ArrayList<>(frames);
  IdentityHashMap<T,Boolean> seen=new IdentityHashMap<>();
  for(T f:copy) {
   if(f==null)throw new InvalidInput(RejectionReason.INVALID_FRAME);
   if(seen.put(f,true)!=null)throw new InvalidInput(RejectionReason.DUPLICATE_FRAME);
  }
  if(!b.verified()) throw new UnverifiedBackend();
  Exception failure=null;
  try {
   for(T f:copy) b.preserve(f);
   b.begin(mode);
   for(int i=0;i<copy.size();i++) b.add(copy.get(i),i==copy.size()-1);
   b.developAndStore();
  } catch(Exception e) { failure=e; throw e; }
  finally { try { b.close(); } catch(Exception e) { if(failure!=null) throw new CleanupFailure(failure,e); else throw e; } }
 }

 static <T> void runWithReadiness(Backend<T> b, Mode mode, ArrayList<T> frames,
                                  long freeBytes, int batteryMv, long bytesPerFrame,
                                  int thermalC, int maxThermalC, long latencyMs, long maxLatencyMs) throws Exception {
  int requested = frames == null ? 0 : frames.size();
  AlphaBurstReadiness.Status ready = AlphaBurstReadiness.evaluate(
   freeBytes, batteryMv, bytesPerFrame, requested, thermalC, maxThermalC);
  if (!ready.ready) {
   throw new IllegalStateException("burst readiness blocked: " + ready.reason);
  }
  if (!AlphaModernParityContract.thermalAndLatencyOk(thermalC, maxThermalC, latencyMs, maxLatencyMs)) {
   throw new IllegalStateException("thermal or latency budget exceeded");
  }
  run(b, mode, frames);
 }
}
