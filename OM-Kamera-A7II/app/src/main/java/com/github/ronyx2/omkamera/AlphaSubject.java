package com.github.ronyx2.omkamera;
/** Coordinate-independent subject ranking. No lens commands. */
public final class AlphaSubject {
 public static final class Face {
  public final int id,score,l,t,r,b; public final boolean eyes;
  public Face(int id,int score,int l,int t,int r,int b,boolean eyes){this.id=id;this.score=score;this.l=l;this.t=t;this.r=r;this.b=b;this.eyes=eyes;}
  boolean valid(){return score>0 && r>l && b>t;}
  double rank(){return ((double)r-l)*((double)b-t)*Math.min(score,100);}
 }
 public static Face select(Face[] faces,int previous){
  Face best=null, old=null; if(faces==null)return null;
  for(Face f:faces)if(f!=null&&f.valid()){if(best==null||f.rank()>best.rank())best=f;if(f.id==previous&&previous>=0&&(old==null||f.rank()>old.rank()))old=f;}
  Face chosen=old!=null&&old.rank()>=best.rank()*0.75?old:best;
  if(chosen!=null&&chosen.id>=0){int matches=0;for(Face f:faces)if(f!=null&&f.valid()&&f.id==chosen.id)matches++;
   if(matches>1)return new Face(-1,chosen.score,chosen.l,chosen.t,chosen.r,chosen.b,chosen.eyes);}
  return chosen;
 }
 public static boolean fresh(long now,long then){return then>=0&&now>=then&&now-then<=750;}
}
