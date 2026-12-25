package com.github.ronyx2.omkamera;
/** Monotonic host-receipt freshness, not a sensor timestamp. */
final class AlphaPreviewPublication<T> {
 private Object owner; private T value; private long at=-1;
 synchronized void start(Object token){owner=token;value=null;at=-1;}
 synchronized void clear(Object token){if(owner==token)value=null;}
 synchronized void stop(){owner=null;value=null;at=-1;}
 synchronized boolean publish(Object token,long received,long now,T next){
  if(token==null||owner!=token||next==null||!fresh(received,now))return false;
  if(received<=at)return false;
  at=received;value=next;return true;
 }
 synchronized T get(long now,boolean visible){return visible&&value!=null&&fresh(at,now)?value:null;}
 static boolean fresh(long at,long now){return at>=0&&now>=at&&now-at<1000;}
}
