package com.github.ronyx2.omkamera;
import java.io.*;
import java.util.*;
/** Explicit measured linear-light radial gain, tied to RAW EXIF and crop geometry. */
public final class AlphaLensCalibration {
    private final double k1,k2; final double distortion,red,blue,corner,psf; private final int w,h;
    private AlphaLensCalibration(int w,int h,double k1,double k2,double distortion,double red,double blue,double corner,double psf){this.w=w;this.h=h;this.k1=k1;this.k2=k2;this.distortion=distortion;this.red=red;this.blue=blue;this.corner=corner;this.psf=psf;}
    private static void require(boolean b,String s)throws IOException{if(!b)throw new IOException(s);}
    private static double number(String s)throws IOException{try{double d=Double.parseDouble(s);require(!Double.isNaN(d)&&!Double.isInfinite(d),"Nonfinite lens coefficient");return d;}catch(NumberFormatException e){throw new IOException("Invalid lens number",e);}}
    private static double exif(RawFile m,int tag)throws IOException{RawFile.Entry e=m.exif.get(tag);require(e!=null&&e.type==5&&e.count==1&&e.data.length==8,"Missing lens exposure metadata");long[] r=m.rational(e,0);require(r[1]>0&&r[0]>0,"Invalid lens exposure metadata");return (double)r[0]/r[1];}
    public static AlphaLensCalibration optional(RawFile m)throws IOException{
        File f=new File(m.file.getPath()+".alpha-lens");return f.exists()?read(f,m):null;
    }
    public static AlphaLensCalibration read(File f,RawFile m)throws IOException{
        require("ILCE-7M2".equals(m.model)&&m.cropW>0&&m.cropW<=8192&&m.cropH>0&&m.cropH<=8192,"Unsupported lens calibration geometry/model");
        require(f.isFile()&&f.length()<=32768,"Invalid lens profile size");
        String lens=RawFile.ascii(m.exif.get(0xa434));require(!lens.isEmpty(),"Missing original lens identity");
        double focal=exif(m,0x920a), aperture=exif(m,0x829d);
        TreeMap<Double,TreeMap<Double,double[]>> grid=new TreeMap<Double,TreeMap<Double,double[]>>();
        boolean v3,v4;
        BufferedReader r=new BufferedReader(new InputStreamReader(new FileInputStream(f),"UTF-8"));
        try{
            String version=r.readLine(); v4="ALPHA-LENS-4".equals(version); v3=v4||"ALPHA-LENS-3".equals(version); boolean v2=v3||"ALPHA-LENS-2".equals(version);
            require((v2||"ALPHA-LENS-1".equals(version))&&m.model.equals(r.readLine())&&lens.equals(r.readLine()),"Lens profile identity mismatch");
            require((m.cropX+" "+m.cropY+" "+m.cropW+" "+m.cropH).equals(r.readLine()),"Lens profile crop mismatch");
            String line;int n=0;Set<String> seen=new HashSet<String>();
            while((line=r.readLine())!=null){if(line.trim().isEmpty()||line.startsWith("#"))continue;
                String[] t=line.trim().split("\\s+");require(t.length==(v4?9:v3?8:v2?7:4)&&++n<=256,"Invalid lens profile record");
                double fmm=number(t[0]),a=number(t[1]),b=number(t[2]),c=number(t[3]);
                require(fmm>=1&&fmm<=2000&&a>=0.7&&a<=64&&b>=0&&c>=0&&b+c<=2,"Lens coefficient outside conservative bounds");
                require(seen.add(fmm+":"+a),"Duplicate lens calibration point");
                double d=v2?number(t[4]):0, red=v2?number(t[5]):0, blue=v2?number(t[6]):0;
                require(Math.abs(d)<=0.25&&Math.abs(red)<=0.03&&Math.abs(blue)<=0.03,"Geometry coefficient outside bounds");
                double corner=v3?number(t[7]):0; require(corner>=0&&corner<=1,"Corner boost outside bounds");
                double psf=v4?number(t[8]):0; require(psf>=0&&psf<=0.08,"PSF neighbor weight outside bounds");
                if(v3||Math.abs(a-aperture)<0.0001){double key=v3?a:aperture; TreeMap<Double,double[]> points=grid.get(key); if(points==null){points=new TreeMap<Double,double[]>();grid.put(key,points);} points.put(fmm,new double[]{b,c,d,red,blue,corner,psf});}
            }
        }finally{r.close();}
        Map.Entry<Double,TreeMap<Double,double[]>> lo=grid.floorEntry(aperture),hi=grid.ceilingEntry(aperture);
        require(lo!=null&&hi!=null,"No bracketing aperture calibration");
        double[] v=atFocal(lo.getValue(),focal);
        if(!lo.getKey().equals(hi.getKey()))v=blend(v,atFocal(hi.getValue(),focal),(aperture-lo.getKey())/(hi.getKey()-lo.getKey()));
        return new AlphaLensCalibration(m.cropW,m.cropH,v[0],v[1],v[2],v[3],v[4],v[5],v[6]);
    }
    private static double[] atFocal(TreeMap<Double,double[]> points,double focal)throws IOException{
        Map.Entry<Double,double[]> lo=points.floorEntry(focal),hi=points.ceilingEntry(focal);
        require(lo!=null&&hi!=null,"No bracketing focal calibration at aperture");
        return blend(lo.getValue(),hi.getValue(),hi.getKey().equals(lo.getKey())?0:(focal-lo.getKey())/(hi.getKey()-lo.getKey()));
    }
    private static double[] blend(double[] a,double[] b,double t){double[] v=new double[a.length];for(int i=0;i<v.length;i++)v[i]=a[i]*(1-t)+b[i]*t;return v;}
    static double apertureOrUnknown(RawFile m){try{return exif(m,0x829d);}catch(IOException e){return 0;}}
    static int isoOrUnknown(RawFile m){RawFile.Entry e=m.exif.get(0x8827);if(e==null||e.count!=1||e.type!=3||e.data.length!=2)return 0;int iso=m.num(e,0,0);return iso==65535?0:iso;}
    public double gain(int x,int y){double dx=2.0*x/Math.max(1,w-1)-1,dy=2.0*y/Math.max(1,h-1)-1;if(w==1)dx=0;if(h==1)dy=0;double q=(dx*dx+dy*dy)/2;return 1+k1*q+k2*q*q;}
    public static int apply(int linear,double gain){return (int)Math.min(65535,Math.max(0,Math.round(linear*gain)));}
}
