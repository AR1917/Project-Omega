package com.github.ronyx2.omkamera;
/** Main-thread countdown identity; old scheduled work cannot trigger a new exposure. */
final class AlphaTimerGate {
 private long generation; private boolean active;
 long start(){active=true;return ++generation;}
 void cancel(){active=false;++generation;}
 boolean valid(long token){return active&&token==generation;}
 boolean consume(long token){if(!valid(token))return false;cancel();return true;}
}
