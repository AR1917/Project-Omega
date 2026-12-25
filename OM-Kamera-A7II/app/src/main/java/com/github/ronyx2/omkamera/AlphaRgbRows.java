package com.github.ronyx2.omkamera;
import java.io.IOException;
/** Bounded-memory post-development RGB16 filter. Shared RGB weights avoid channel-dependent edge shifts. */
public final class AlphaRgbRows implements RawTools.ByteSink {
    public enum Strength { DETAIL, CLEAN }
    private final int width, height, stride, threshold, amount;
    private final RawTools.ByteSink sink;
    private byte[] prev, cur, next, output;
    private int received, emitted;
    private final double corner, attenuation, psf;
    private final double[] linear;
    public AlphaRgbRows(int width,int height,Strength strength,RawTools.ByteSink sink) {
        this(width,height,strength,sink,0,0,0);
    }
    public AlphaRgbRows(int width,int height,Strength strength,RawTools.ByteSink sink,double corner,double aperture,int iso) {
        this(width,height,strength,sink,corner,aperture,iso,0);
    }
    public AlphaRgbRows(int width,int height,Strength strength,RawTools.ByteSink sink,double corner,double aperture,int iso,double psf) {
        if(width<1 || width>8192 || height<1 || strength==null || sink==null) throw new IllegalArgumentException("filter geometry");
        if(!(corner>=0&&corner<=1))throw new IllegalArgumentException("corner");
        if(!(psf>=0&&psf<=0.08))throw new IllegalArgumentException("PSF");
        this.psf=strength==Strength.DETAIL?psf:0;
        linear=this.psf>0?new double[65536]:null;
        if(linear!=null)for(int i=0;i<linear.length;i++){double v=i/65535.0;linear[i]=v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4);}
        this.corner=corner;this.attenuation=attenuation(aperture,iso);
        this.width=width;this.height=height;this.sink=sink;stride=width*6;
        threshold=strength==Strength.CLEAN?1800:800; amount=strength==Strength.CLEAN?1:2;
        prev=new byte[stride];cur=new byte[stride];next=new byte[stride];output=new byte[stride];
    }
    static double attenuation(double aperture,int iso){
        double a=aperture>8?Math.max(0.4,8/aperture):1;
        double n=iso>800?Math.max(0.25,Math.sqrt(800.0/iso)):1;
        return a*n;
    }
    private static int get(byte[] a,int i){return (a[i]&255)|((a[i+1]&255)<<8);}
    private static void put(byte[] a,int i,int v){a[i]=(byte)v;a[i+1]=(byte)(v>>8);}
    private int weight(byte[] a,int i,int j){int d=0;for(int c=0;c<6;c+=2)d=Math.max(d,Math.abs(get(a,i+c)-get(cur,j+c)));return Math.max(0,256-d*256/threshold);}
    @Override public void write(byte[] b,int len)throws IOException {
        if(b==null||len!=stride||b.length<len||received>=height)throw new IOException("unexpected RGB row");
        if(received==0){System.arraycopy(b,0,cur,0,stride);System.arraycopy(b,0,prev,0,stride);}
        else {System.arraycopy(b,0,next,0,stride);emit();byte[] t=prev;prev=cur;cur=next;next=t;}
        received++;
    }
    private void emit()throws IOException {
        for(int x=0;x<width;x++){
            double dx=width==1?0:2.0*x/(width-1)-1,dy=height==1?0:2.0*emitted/(height-1)-1;
            double factor=attenuation*(1+corner*(dx*dx+dy*dy)/2);
            int i=x*6,l=Math.max(0,x-1)*6,r=Math.min(width-1,x+1)*6;
            int wl=weight(cur,l,i),wr=weight(cur,r,i),wu=weight(prev,i,i),wd=weight(next,i,i);
            int total=512+wl+wr+wu+wd;
            for(int c=0;c<6;c+=2){int v=get(cur,i+c),a=get(cur,l+c),b=get(cur,r+c),u=get(prev,i+c),d=get(next,i+c);
                int smooth=(512*v+wl*a+wr*b+wu*u+wd*d+total/2)/total;
                int lo=Math.min(v,Math.min(Math.min(a,b),Math.min(u,d))),hi=Math.max(v,Math.max(Math.max(a,b),Math.max(u,d)));
                int contrast=hi-lo,detail=v-(a+b+u+d+2)/4;
                // Avoid sharpening flat noise and strong edges; never create local overshoot.
                int boost=contrast>threshold && contrast<12000 ? Math.max(-512,Math.min(512,(int)(detail*amount*factor/8))):0;
                if(linear!=null){
                    // First-order inverse of measured cross PSF, not iterative deconvolution.
                    double delta=psf*(4*linear[v]-linear[a]-linear[b]-linear[u]-linear[d]);
                    double recovered=linear[v]+delta*attenuation;
                    double encoded=recovered<=.0031308?12.92*recovered:1.055*Math.pow(recovered,1/2.4)-.055;
                    int correction=(int)Math.round(65535*encoded)-v;
                    boost=contrast>threshold&&contrast<12000?Math.max(-512,Math.min(512,correction)):0;
                }
                put(output,i+c,Math.max(lo,Math.min(hi,smooth+boost)));
            }
        }
        sink.write(output,stride);emitted++;
    }
    public void finish()throws IOException {
        if(received!=height||emitted!=height-1)throw new IOException("incomplete RGB stream");
        System.arraycopy(cur,0,next,0,stride);emit();
    }
}
