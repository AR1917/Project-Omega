package com.github.ronyx2.omkamera;
/** Local preview texture metrics; not a subject detector or AF lock signal. */
final class AlphaFocus {
 final int[] zones; final int best, contrast;
 AlphaFocus(int[] z,int b,int c){zones=z;best=b;contrast=c;}
 static AlphaFocus measure(int[] p,int w,int h){
  if(p==null||w<9||h<9||(long)w*h!=p.length)throw new IllegalArgumentException("frame");
  int[] z=new int[9]; long[] sums=new long[9]; int[] counts=new int[9];
  for(int y=1;y<h-1;y+=2)for(int x=1;x<w-1;x+=2){int i=y*w+x,k=(int)((long)y*3/h)*3+(int)((long)x*3/w); sums[k]+=Math.max(0,AlphaCinema.edge(p,i,w)-16);counts[k]++;}
  int best=0, min=Integer.MAX_VALUE;
  for(int k=0;k<9;k++){z[k]=counts[k]==0?0:(int)(sums[k]/counts[k]);if(z[k]>z[best])best=k;min=Math.min(min,z[k]);}
  return new AlphaFocus(z,z[best]<8?-1:best,z[best]-min);
 }
 String advice(){return best<0?"Low preview detail":"Texture zone "+(best/3+1)+","+(best%3+1);}
}
