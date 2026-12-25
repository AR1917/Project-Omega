package com.github.ronyx2.omkamera;
/** Reject callbacks from cancelled or superseded autofocus requests. Main-thread use. */
final class AlphaAfRequest {
    private long generation;
    private boolean active;
    private Object source;
    synchronized long begin(Object camera) { if(camera==null)throw new IllegalArgumentException(); source=camera; active=true; return ++generation; }
    synchronized boolean accept(long token,Object camera) { return camera!=null && camera==source && consume(token); }
    synchronized long begin() { source=null; active=true; return ++generation; }
    synchronized void cancel() { source=null; active=false; ++generation; }
    synchronized boolean accept(long token) { return source==null && consume(token); }
    synchronized long feedbackGeneration() { return generation; }
    synchronized boolean currentFeedback(long token) { return token == generation; }
    private boolean consume(long token) { if (!active || token!=generation) return false; active=false; source=null; return true; }
}
