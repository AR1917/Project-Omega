package com.github.ronyx2.omkamera;
/** Receipt-time generation only: cannot identify a late native callback received during a newer shot. */
final class AlphaShutterGate {
 private long generation; private boolean armed;
 synchronized void arm(){++generation;armed=true;}
 synchronized void clear(){++generation;armed=false;}
 synchronized long receipt(){return armed?generation:0;}
 synchronized boolean accepts(long token){return armed&&token!=0&&token==generation;}
}
