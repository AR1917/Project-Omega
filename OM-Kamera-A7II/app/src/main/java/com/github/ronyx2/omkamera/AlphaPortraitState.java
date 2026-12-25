package com.github.ronyx2.omkamera;
/** Atomic face observations, scoped to one listener registration. Host receipt time only. */
final class AlphaPortraitState {
 static final class Observation {
  final AlphaSubject.Face face; final long time; final double speed;
  Observation(AlphaSubject.Face f,long t,double s){face=f;time=t;speed=s;}
 }
 private long generation; private boolean active; private Observation current;
 synchronized long start(){active=true;current=null;return ++generation;}
 synchronized void stop(){active=false;current=null;++generation;}
 synchronized void update(long token,AlphaSubject.Face[] faces,long now){
  if(!active||token!=generation||now<0||(current!=null&&now<=current.time))return;
  Observation old=current;
  AlphaSubject.Face previous=old!=null&&AlphaSubject.fresh(now,old.time)?old.face:null;
  AlphaSubject.Face f=AlphaSubject.select(faces,previous==null?-1:previous.id);
  if(previous!=null && f!=null && f.id==previous.id && !AlphaMotion.sameTrack(previous,f))
      f=AlphaSubject.select(faces,-1);
  current=new Observation(f,now,old==null?Double.NaN:AlphaMotion.speed(old.face,old.time,f,now));
 }
 synchronized Observation get(long now){return active&&current!=null&&current.face!=null&&AlphaSubject.fresh(now,current.time)?current:null;}
}
