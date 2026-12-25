package com.github.ronyx2.omkamera;
import java.io.*;
import java.security.MessageDigest;
import java.util.Arrays;
/** Host diagnostic exercising the same pure-Java decoder as the camera branch.
 * Input authenticity is never inferred from EXIF. No write operations on the input. */
public final class RawValidate {
 static String hex(byte[] input){StringBuilder s=new StringBuilder();for(byte b:input){int v=b&255;if(v<16)s.append('0');s.append(Integer.toHexString(v));}return s.toString();}
 static String digest(File f)throws Exception{
  MessageDigest d=MessageDigest.getInstance("SHA-256");InputStream i=new FileInputStream(f);
  try{byte[] b=new byte[65536];int n;while((n=i.read(b))!=-1)d.update(b,0,n);}finally{i.close();}
  return hex(d.digest());
 }
 static final class Result {
  String hash,pixels,model,firmware;int w,h,compression,bits,white;int[] cfa,black;
  long[] counts=new long[4],clipped=new long[4],blackOrBelow=new long[4],sum=new long[4];
  int[] min={65536,65536,65536,65536},max={-1,-1,-1,-1};
  public String toString(){return "source_sha256="+hash+" decoded_le16_sha256="+pixels+" model="+model+" decoded="+w+"x"+h+" compression="+compression+
  " firmware="+firmware+" bits="+bits+" cfa="+Arrays.toString(cfa)+" black="+Arrays.toString(black)+" white="+white+
  " phase_counts="+Arrays.toString(counts)+" phase_min="+Arrays.toString(min)+" phase_max="+Arrays.toString(max)+" phase_sum="+Arrays.toString(sum)+
  " phase_at_or_above_white="+Arrays.toString(clipped)+" phase_at_or_below_black="+Arrays.toString(blackOrBelow)+" provenance=unverified";}
 }
 static Result validate(File f)throws Exception{
  Result out=new Result();out.hash=digest(f);MessageDigest pixel=MessageDigest.getInstance("SHA-256");
  RawFile.useNative=false;RawFile r=new RawFile(f);
  try{
   if(!"ILCE-7M2".equals(r.model)||!"SONY".equalsIgnoreCase(r.make))throw new IOException("Unexpected camera metadata");
   out.model=r.model;out.w=r.width;out.h=r.height;out.compression=r.compression;
   String software=RawFile.ascii(r.ifd0.get(0x0131));
   out.firmware=software.matches("ILCE-7M2 v[0-9]+\\.[0-9]+") ? software.substring("ILCE-7M2 v".length()) : "unknown";
   out.bits=r.bitsPerSample;out.cfa=r.cfa.clone();out.black=r.black.clone();out.white=r.white;
   int[] row=new int[r.width];byte[] bytes=new byte[r.width*2];
   for(int y=0;y<r.height;y++){
    Arrays.fill(row,-1);r.readRow(y,row);
    for(int x=0;x<r.width;x++){
     int v=row[x], phase=(y&1)*2+(x&1);
     if(v<0||v>65535)throw new IOException("Missing/out-of-range pixel at "+x+","+y);
     out.counts[phase]++;out.sum[phase]+=v;out.min[phase]=Math.min(out.min[phase],v);out.max[phase]=Math.max(out.max[phase],v);
     if(v>=r.white)out.clipped[phase]++;if(v<=r.black[phase])out.blackOrBelow[phase]++;
     bytes[x*2]=(byte)v;bytes[x*2+1]=(byte)(v>>>8);
    }
    pixel.update(bytes);
   }
   out.pixels=hex(pixel.digest());
  }finally{r.close();}
  if(!out.hash.equals(digest(f)))throw new IOException("Input changed during validation");
  return out;
 }
 public static void main(String[] args)throws Exception{
  if(args.length==0)throw new IllegalArgumentException("Provide at least one operator-supplied RAW file");
  for(String p:args)System.out.println(validate(new File(p)));
 }
}
