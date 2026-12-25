package com.github.ronyx2.omkamera;
import java.io.IOException;
/** Inverse radial mapping of RGB16 rows, bounded by a fixed memory budget. */
public final class AlphaGeometryRows implements RawTools.ByteSink {
    private final int w,h,stride,radius; private final double d,r,b;
    private final byte[][] rows; private final byte[] out; private final RawTools.ByteSink sink;
    private int received,emitted; private final double[] linear=new double[65536];
    public AlphaGeometryRows(int w,int h,double d,double r,double b,RawTools.ByteSink sink)throws IOException {
        if(w<1||w>8192||h<1||h>8192||sink==null||!finite(d)||!finite(r)||!finite(b)||Math.abs(d)>.25||Math.abs(r)>.03||Math.abs(b)>.03)throw new IOException("Invalid geometry");
        this.w=w;this.h=h;this.d=d;this.r=r;this.b=b;this.sink=sink;stride=w*6;
        radius=(int)Math.ceil((h-1)*.5*(Math.abs(d)+Math.max(Math.abs(r),Math.abs(b))))+1;
        int count=Math.min(h,2*radius+1);
        if((long)count*stride+stride+65536L*8>8L*1024*1024)throw new IOException("Geometry exceeds 8 MiB buffer budget; use standard conversion");
        rows=new byte[count][stride];out=new byte[stride];
        for(int i=0;i<linear.length;i++){double v=i/65535.0;linear[i]=v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4);}
    }
    private static boolean finite(double x){return !Double.isNaN(x)&&!Double.isInfinite(x);}
    private static double clamp(double x,double max){return Math.max(0,Math.min(max,x));}
    private int get(int x,int y,int c){byte[] a=rows[y%rows.length];int i=x*6+c*2;return (a[i]&255)|((a[i+1]&255)<<8);}
    private int sample(double x,double y,int c){x=clamp(x,w-1);y=clamp(y,h-1);int x0=(int)x,y0=(int)y,x1=Math.min(w-1,x0+1),y1=Math.min(h-1,y0+1);double fx=x-x0,fy=y-y0;
        if(fx==0&&fy==0)return get(x0,y0,c);
        double v=(1-fy)*((1-fx)*linear[get(x0,y0,c)]+fx*linear[get(x1,y0,c)])+fy*((1-fx)*linear[get(x0,y1,c)]+fx*linear[get(x1,y1,c)]);
        return (int)Math.round(65535*(v<=.0031308?12.92*v:1.055*Math.pow(v,1/2.4)-.055));
    }
    private void emit()throws IOException{double cx=(w-1)*.5,cy=(h-1)*.5,dy=emitted-cy;for(int x=0;x<w;x++){double dx=x-cx,q=((cx==0?0:dx*dx/(cx*cx))+(cy==0?0:dy*dy/(cy*cy)))*.5;for(int c=0;c<3;c++){double k=1+(d+(c==0?r:c==2?b:0))*q;int v=sample(cx+dx*k,cy+dy*k,c),i=x*6+c*2;out[i]=(byte)v;out[i+1]=(byte)(v>>8);}}sink.write(out,stride);emitted++;}
    public void write(byte[] a,int n)throws IOException{if(a==null||n!=stride||a.length<n||received>=h)throw new IOException("Invalid geometry row");System.arraycopy(a,0,rows[received%rows.length],0,n);received++;while(emitted<h&&emitted+radius<received)emit();}
    public void finish()throws IOException{if(received!=h)throw new IOException("Incomplete geometry stream");while(emitted<h)emit();}
}
