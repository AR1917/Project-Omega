package com.github.ronyx2.omkamera;
/** Preview-domain tools only; no native recording controls. */
final class AlphaCinema {
    static int falseColor(int c) {
        int y=AlphaLimits.luma(c);
        return y<16?0xff7136b0:y<48?0xff235ad4:y<96?0xff28a8b0:y<144?0xff888888:y<192?0xff38ad58:y<235?0xffe8c52a:0xffed3939;
    }
    static int[] waveform(int[] p,int w,int h){
        if(w<=0||h<=0||p==null||(long)w*h!=p.length) throw new IllegalArgumentException("frame");
        int[] a=new int[64*32];
        for(int y=0;y<h;y+=2) for(int x=0;x<w;x+=2) a[(31-AlphaLimits.luma(p[y*w+x])/8)*64+(int)(64L*x/w)]++;
        return a;
    }
    static int edge(int[] p,int i,int w){
        int a=AlphaLimits.luma(p[i-w-1]),b=AlphaLimits.luma(p[i-w]),c=AlphaLimits.luma(p[i-w+1]);
        int d=AlphaLimits.luma(p[i-1]),f=AlphaLimits.luma(p[i+1]);
        int g=AlphaLimits.luma(p[i+w-1]),h=AlphaLimits.luma(p[i+w]),j=AlphaLimits.luma(p[i+w+1]);
        return (Math.abs(c+2*f+j-a-2*d-g)+Math.abs(g+2*h+j-a-2*b-c))/4;
    }
    static double shutter(double fps,double angle){if(!(fps>0&&fps<=240&&angle>0&&angle<=360))throw new IllegalArgumentException("fps/angle");return angle/(360*fps);}
    static int focusStep(int requested,int pos,int max){return max>0&&pos>=0&&pos<=max?(pos==max?0:requested):requested;}
    static int[] bracket(int base,int count,int step){if(count<3||count>9||count%2==0||step<1||step>9||base< -15||base>15)throw new IllegalArgumentException("bracket");int[] a=new int[count];int k=1;for(int d=1;d<=count/2;d++){if(base-d*step>=-15)a[k++]=-d*step;if(base+d*step<=15)a[k++]=d*step;}return java.util.Arrays.copyOf(a,k);}
}
