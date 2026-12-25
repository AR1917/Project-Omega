package com.github.ronyx2.omkamera;

import java.io.*;
import java.util.*;

/** Explicit per-image measured calibration; no automatic inference from scene content. */
public final class AlphaSensorCalibration {
    private final int w,h,white;
    private final int[] rows,cols,black;
    private final Map<Integer,Set<Integer>> defects = new HashMap<Integer,Set<Integer>>();
    private AlphaSensorCalibration(RawFile m) {
        w=m.width;h=m.height;white=m.white;black=m.black.clone();rows=new int[h];cols=new int[w];
    }
    private static int integer(String s) throws IOException {
        try {return Integer.parseInt(s);} catch(NumberFormatException e){throw new IOException("Invalid calibration integer",e);}
    }
    private static void require(boolean b,String message)throws IOException {if(!b)throw new IOException(message);}
    /** Format: ALPHA-CAL-1, model, width height white, four CFA values, then R/C/P records. */
    public static AlphaSensorCalibration read(File f,RawFile m)throws IOException {
        require("ILCE-7M2".equals(m.model),"Calibration requires ILCE-7M2");
        require(m.width>=2&&m.width<=8192&&m.height>=2&&m.height<=8192&&m.rawWidth>=m.width&&m.rawWidth<=8192,"Invalid calibration geometry");
        require(m.white>0&&m.white<=65535&&f.isFile()&&f.length()<=262144,"Invalid calibration file");
        for(int v:m.black)require(v>=0&&v<m.white,"Invalid black level");
        AlphaSensorCalibration c=new AlphaSensorCalibration(m);
        BufferedReader r=new BufferedReader(new InputStreamReader(new FileInputStream(f),"UTF-8"));
        try {
            require("ALPHA-CAL-1".equals(r.readLine())&&m.model.equals(r.readLine()),"Calibration model/version mismatch");
            require((m.width+" "+m.height+" "+m.white).equals(r.readLine()),"Calibration geometry/white mismatch");
            require((m.cfa[0]+" "+m.cfa[1]+" "+m.cfa[2]+" "+m.cfa[3]).equals(r.readLine()),"Calibration CFA mismatch");
            require((m.black[0]+" "+m.black[1]+" "+m.black[2]+" "+m.black[3]).equals(r.readLine()),"Calibration black mismatch");
            boolean[] seenR=new boolean[c.h],seenC=new boolean[c.w];int n=0;String line;
            while((line=r.readLine())!=null){
                if(line.trim().isEmpty()||line.startsWith("#"))continue;
                String[] t=line.trim().split("\\s+");require(t.length==3,"Invalid calibration record");
                int a=integer(t[1]),b=integer(t[2]);
                if("R".equals(t[0])||"C".equals(t[0])){
                    boolean row="R".equals(t[0]);int[] dest=row?c.rows:c.cols;boolean[] seen=row?seenR:seenC;
                    require(a>=0&&a<dest.length&&!seen[a]&&Math.abs((long)b)<=Math.min(2048,m.white/4),"Invalid/duplicate offset");seen[a]=true;dest[a]=b;
                }else if("P".equals(t[0])){
                    require(a>=0&&a<c.w&&b>=0&&b<c.h&&++n<=4096,"Invalid/too many defects");
                    Set<Integer> s=c.defects.get(b);if(s==null){s=new HashSet<Integer>();c.defects.put(b,s);}require(s.add(a),"Duplicate defect");
                }else throw new IOException("Unknown calibration record");
            }
        }finally{r.close();}
        return c;
    }
    private boolean bad(int x,int y){Set<Integer>s=defects.get(y);return s!=null&&s.contains(x);}
    private int corrected(int v,int x,int y){if(v>=white||rows[y]+cols[x]==0)return v;return Math.max(black[(y&1)*2+(x&1)],Math.min(white,v-rows[y]-cols[x]));}
    public RawTools.Rows wrap(final RawTools.Rows src){
        return new RawTools.Rows(){
            private final int[] original=new int[src.meta().rawWidth], neighbor=new int[src.meta().rawWidth];
            public RawFile meta(){return src.meta();}
            public void close(){src.close();}
            public void row(int y,int[] out)throws IOException{
                src.row(y,original);System.arraycopy(original,0,out,0,w);
                for(int x=0;x<w;x++)out[x]=corrected(original[x],x,y);
                Set<Integer> s=defects.get(y);if(s==null)return;
                for(int x:s){long sum=0;int count=0;
                    for(int dx=-4;dx<=4;dx+=2){int xx=x+dx;if(dx!=0&&xx>=0&&xx<w&&!bad(xx,y)&&original[xx]<white){sum+=corrected(original[xx],xx,y);count++;}}
                    if(count<2)for(int dy=-2;dy<=2;dy+=4){int yy=y+dy;if(yy>=0&&yy<h&&!bad(x,yy)){src.row(yy,neighbor);if(neighbor[x]<white){sum+=corrected(neighbor[x],x,yy);count++;}}}
                    if(count>0)out[x]=(int)((sum+count/2)/count);
                }
            }
        };
    }
    public static RawTools.Rows optional(RawTools.Rows src)throws IOException{
        File f=new File(src.meta().file.getPath()+".alpha-cal");
        return f.exists()?read(f,src.meta()).wrap(src):src;
    }
}
