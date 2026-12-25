package com.github.ronyx2.omkamera;
/** Processed preview metrics, not RAW exposure or native AF confirmation. */
final class AlphaPreview {
    final int red, green, blue, dark, detail, nearClip, anyClip;
    AlphaPreview(int r,int g,int b,int d,int f,int near,int any){red=r;green=g;blue=b;dark=d;detail=f;nearClip=near;anyClip=any;}
    static AlphaPreview measure(int[] p,int w,int h){
        if(p==null || w<3 || h<3 || (long)w*h!=p.length) throw new IllegalArgumentException("frame");
        long r=0,g=0,b=0,d=0,n=0,edge=0,k=0,near=0,any=0;
        for(int y=0;y<h;y++) for(int x=0;x<w;x++){int c=p[y*w+x];n++;
            if(((c>>>16)&255)>=254)r++; if(((c>>>8)&255)>=254)g++; if((c&255)>=254)b++;
            int max=Math.max((c>>>16)&255,Math.max((c>>>8)&255,c&255));
            if(max>=254)any++; else if(max>=245)near++;
            if(AlphaLimits.luma(c)<=8)d++;
        }
        for(int y=Math.max(1,h/3);y<Math.min(h-1,2*h/3);y+=2) for(int x=Math.max(1,w/3);x<Math.min(w-1,2*w/3);x+=2){int i=y*w+x; edge+=Math.abs(4*AlphaLimits.luma(p[i])-AlphaLimits.luma(p[i-1])-AlphaLimits.luma(p[i+1])-AlphaLimits.luma(p[i-w])-AlphaLimits.luma(p[i+w]));k++;}
        return new AlphaPreview((int)(1000*r/n),(int)(1000*g/n),(int)(1000*b/n),(int)(1000*d/n),k==0?0:(int)(edge/k),(int)(1000*near/n),(int)(1000*any/n));
    }
}
