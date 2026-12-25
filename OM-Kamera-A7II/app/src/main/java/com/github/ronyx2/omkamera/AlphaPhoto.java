package com.github.ronyx2.omkamera;
/** Advisory metrics on processed preview; never writes camera settings. */
final class AlphaPhoto {
 final int bright,dark,change,detail; final boolean bracket;
 AlphaPhoto(int b,int d,int c,int s){bright=b;dark=d;change=c;detail=s;bracket=b>=20&&d>=100;}
 static AlphaPhoto measure(int[] p,int w,int h,int[] previous){
  if(p==null||w<3||h<3||(long)w*h!=p.length)throw new IllegalArgumentException("frame");
  long bright=0,dark=0,delta=0,n=0,edges=0,k=0;
  boolean comparable=previous!=null&&previous.length==p.length;
  for(int y=0;y<h;y+=3)for(int x=0;x<w;x+=3){int i=y*w+x,c=p[i],l=AlphaLimits.luma(c);n++;
   if(Math.max((c>>16)&255,Math.max((c>>8)&255,c&255))>=250)bright++;
   if(l<=24)dark++;
   if(comparable)delta+=Math.abs(l-AlphaLimits.luma(previous[i]));
   if(x>0&&y>0&&x<w-1&&y<h-1){edges+=Math.max(0,AlphaCinema.edge(p,i,w)-12);k++;}
  }
  return new AlphaPhoto((int)(1000*bright/n),(int)(1000*dark/n),comparable?(int)(delta/n):-1,k==0?0:(int)(edges/k));
 }
 String advice(){return bracket?"Consider HDR bracket":bright>=20?"Check highlights":dark>=300?"Check shadow noise":"Check focus and exposure";}
}
