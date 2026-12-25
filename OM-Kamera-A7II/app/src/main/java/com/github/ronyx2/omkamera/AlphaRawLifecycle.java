package com.github.ronyx2.omkamera;

import java.util.IdentityHashMap;
import java.util.ArrayList;

/** Offline-testable ownership contract. No Sony calls; adapters must prove ownership first. */
final class AlphaRawLifecycle<T> {
    interface Release<T> { void release(T value); }
    private final IdentityHashMap<T,Boolean> seen = new IdentityHashMap<>();
    private final ArrayList<T> owned = new ArrayList<>();
    private final Release<T> release;
    private final int limit;
    private boolean closed;
    AlphaRawLifecycle(int limit, Release<T> release) {
        if(limit<2 || limit>32 || release==null) throw new IllegalArgumentException();
        this.limit=limit; this.release=release;
    }
    /** Borrowed handles are never released. Caller retains rejected handles. */
    synchronized boolean accept(T value, boolean ownershipVerified) {
        if(closed || value==null || seen.containsKey(value) || seen.size()>=limit) return false;
        seen.put(value,ownershipVerified);
        if(ownershipVerified) owned.add(value);
        return true;
    }
    synchronized boolean ready() { return !closed && seen.size()>=2; }
    synchronized int count() { return seen.size(); }
    /** Release once, reverse acquisition order; continue after individual failures. */
    public synchronized void close() {
        if(closed) return;
        closed=true;
        RuntimeException failure=null;
        for(int i=owned.size()-1;i>=0;i--) {
            try { release.release(owned.get(i)); }
            catch(RuntimeException e) { if(failure==null) failure=e; }
        }
        owned.clear(); seen.clear();
        if(failure!=null) throw failure;
    }
}
