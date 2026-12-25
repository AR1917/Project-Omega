package com.github.ronyx2.omkamera;
/** Conservative preview-only noise and temporal detail heuristics. */
final class AlphaFocusAssist {
 static int threshold(int[] p,int w,int h,int base){
  if(base<=0)return base;
  if(p==null||w<3||h<3||(long)w*h!=p.length)return base;
  int[] hist=new int[256], vertical=new int[256]; int n=0;
  for(int y=1;y<h-1;y+=5)for(int x=1;x<w-1;x+=5){int i=y*w+x; int a=AlphaLimits.luma(p[i-1]),b=AlphaLimits.luma(p[i]),c=AlphaLimits.luma(p[i+1]);hist[Math.min(255,Math.abs(a-2*b+c))]++;vertical[Math.min(255,Math.abs(AlphaLimits.luma(p[i-w])-2*b+AlphaLimits.luma(p[i+w]))) ]++;n++;}
  int k=0,s=hist[0];while(s<(n+3)/4&&k<255)s+=hist[++k];
  int v=0,t=vertical[0];while(t<(n+3)/4&&v<255)t+=vertical[++v];
  return (int)Math.min(Integer.MAX_VALUE,(long)base+Math.min(32,Math.max(k,v)*2));
 }
 static boolean continuous(boolean previous,int pw,int ph,int w,int h,long at,long now){return previous&&pw==w&&ph==h&&AlphaPreviewPublication.fresh(at,now);}
 private int last=-1, direction=0, reversals=0, zone=-1;
 void reset(){last=-1;direction=0;reversals=0;zone=-1;}
 boolean update(AlphaFocus f,int change){
  if(f==null||f.best<0||f.zones==null||f.best>=f.zones.length||change<0||change>12){reset();return false;}
  if(zone!=f.best){reset();zone=f.best;}
  int v=f.zones[zone];
  if(last>=0){int d=v-last;if(Math.abs(d)>=Math.max(4,last/8)){int sign=d>0?1:-1;if(direction!=0&&sign!=direction)reversals++;direction=sign;}else reversals=Math.max(0,reversals-1);}
  last=v;return reversals>=3;
 }
}
