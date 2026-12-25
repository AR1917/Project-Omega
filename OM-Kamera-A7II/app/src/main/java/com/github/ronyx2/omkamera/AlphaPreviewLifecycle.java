package com.github.ronyx2.omkamera;
/** Host-only generation guard. Call invalidate on every mode/crop/capture transition. */
public final class AlphaPreviewLifecycle {
 private long generation=0, last=-1; private boolean live=false;
 public synchronized long invalidate(boolean nextLive){
  if(generation==Long.MAX_VALUE) throw new IllegalStateException("generation exhausted");
  generation++; last=-1; live=nextLive; return generation;
 }
 public synchronized long accept(long token,long sensorMs){
  if(!live||token!=generation||sensorMs<0||sensorMs<=last)return -1;
  long previous=last; last=sensorMs; return previous;
 }
}
