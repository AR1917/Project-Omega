package com.github.ronyx2.omkamera;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.Arrays;
public class AlphaEnhancedTiffTest {
 static void check(boolean b) { if(!b) throw new AssertionError(); }
 static void entry(ByteBuffer b,int tag,int type,int val){b.putShort((short)tag).putShort((short)type).putInt(1).putInt(val);}
 public static void main(String[] args) throws Exception {
  Path dir=Files.createTempDirectory("alpha-tiff"); File raw=dir.resolve("test.ARW").toFile(), out=dir.resolve("test.TIF").toFile(), cancel=dir.resolve("cancel.TIF").toFile();
  ByteBuffer b=ByteBuffer.allocate(92+8*8*2).order(ByteOrder.LITTLE_ENDIAN);
  b.put((byte)'I').put((byte)'I').putShort((short)42).putInt(8).putShort((short)1);entry(b,0x14a,4,26);b.putInt(0);
  b.putShort((short)5);entry(b,0x100,4,8);entry(b,0x101,4,8);entry(b,0x102,3,16);entry(b,0x103,3,1);entry(b,0x111,4,92);b.putInt(0);
  for(int y=0;y<8;y++)for(int x=0;x<8;x++)b.putShort((short)(1000+x*200+y*100));
  Files.write(raw.toPath(),b.array()); byte[] original=Files.readAllBytes(raw.toPath());
  RawFile.useNative=false; RawTools.Rows rows=RawTools.single(new RawFile(raw));
  try {
   RawTools.writeEnhancedTiff(out,rows,null,"Alpha test",null);
   byte[] result=Files.readAllBytes(out.toPath()); check(result.length>384 && result[0]=='I' && result[1]=='I');
   check(Arrays.equals(original,Files.readAllBytes(raw.toPath())));
   java.awt.image.BufferedImage image=javax.imageio.ImageIO.read(out); check(image!=null && image.getWidth()==8 && image.getHeight()==8 && image.getSampleModel().getSampleSize(0)==16);
   try {RawTools.writeEnhancedTiff(out,rows,null,"test",null);throw new AssertionError();}catch(IOException expected){} check(Arrays.equals(result,Files.readAllBytes(out.toPath())));
   try {RawTools.writeEnhancedTiff(raw,rows,null,"test",null);throw new AssertionError();}catch(IOException expected){} check(Arrays.equals(original,Files.readAllBytes(raw.toPath())));
   try {RawTools.writeEnhancedTiff(cancel,rows,null,"test",(d,t)->false);throw new AssertionError();}catch(IOException expected){} check(!cancel.exists());
   File filtered=dir.resolve("filtered.TIF").toFile();
   try {
    RawTools.writeFilteredTiff(filtered,rows,null,"test",null,AlphaRgbRows.Strength.CLEAN);
    java.awt.image.BufferedImage fi=javax.imageio.ImageIO.read(filtered);check(fi!=null && fi.getWidth()==8 && fi.getHeight()==8 && fi.getSampleModel().getSampleSize(0)==16);
    check(Arrays.equals(original,Files.readAllBytes(raw.toPath())));
    try {RawTools.writeFilteredTiff(cancel,rows,null,"test",(d,t)->false,AlphaRgbRows.Strength.DETAIL);throw new AssertionError();}catch(IOException expected){} check(!cancel.exists());
   } finally {filtered.delete();}
   File profile=new File(raw.getPath()+".alpha-cal"), calibrated=dir.resolve("calibrated.TIF").toFile();
   RawFile m=rows.meta();m.model="ILCE-7M2";
   String header="ALPHA-CAL-1\n"+m.model+"\n"+m.width+" "+m.height+" "+m.white+"\n"+m.cfa[0]+" "+m.cfa[1]+" "+m.cfa[2]+" "+m.cfa[3]+"\n"+m.black[0]+" "+m.black[1]+" "+m.black[2]+" "+m.black[3]+"\n";
   try {
    check(AlphaSensorCalibration.optional(rows)==rows);
    Files.write(profile.toPath(),(header+"R 2 100\nC 3 50\nP 4 2\n").getBytes("UTF-8"));
    RawTools.Rows corrected=AlphaSensorCalibration.optional(rows);int[] a=new int[m.rawWidth],c=new int[m.rawWidth];rows.row(2,a);corrected.row(2,c);
    check(c[3]==a[3]-150);check(c[0]==a[0]-100);check(c[4]==(a[0]+a[2]+a[6]-300+1)/3);
    rows.row(1,a);corrected.row(1,c);check(c[3]==a[3]-50&&c[2]==a[2]);
    RawTools.writeFilteredTiff(calibrated,rows,null,"calibrated",null,AlphaRgbRows.Strength.CLEAN);check(javax.imageio.ImageIO.read(calibrated)!=null);
    check(Arrays.equals(original,Files.readAllBytes(raw.toPath())));
    Files.write(profile.toPath(),(header+"R 2 100\nR 2 50\n").getBytes("UTF-8"));
    try {RawTools.writeEnhancedTiff(cancel,rows,null,"bad profile",null);throw new AssertionError();}catch(IOException expected){}check(!cancel.exists());
    Files.write(profile.toPath(),(header.replace("ILCE-7M2","ILCE-7RM2")).getBytes("UTF-8"));
    try {AlphaSensorCalibration.optional(rows);throw new AssertionError();}catch(IOException expected){}check(true);
    Files.write(profile.toPath(),(header+"P 999 2\n").getBytes("UTF-8"));
    try {AlphaSensorCalibration.optional(rows);throw new AssertionError();}catch(IOException expected){}check(true);
   } finally {profile.delete();calibrated.delete();}
   File lp=new File(raw.getPath()+".alpha-lens"), optical=dir.resolve("optical.TIF").toFile();
   try {
    String lens="FE 24-70mm F2.8 GM II";
    byte[] name=(lens+"\0").getBytes("ISO-8859-1");
    m.exif.put(0xa434,new RawFile.Entry(0xa434,2,name.length,name));
    m.exif.put(0x920a,new RawFile.Entry(0x920a,5,1,ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putInt(50).putInt(1).array()));
    m.exif.put(0x829d,new RawFile.Entry(0x829d,5,1,ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN).putInt(28).putInt(10).array()));
    String lh="ALPHA-LENS-1\nILCE-7M2\n"+lens+"\n"+m.cropX+" "+m.cropY+" "+m.cropW+" "+m.cropH+"\n";
    check(AlphaLensCalibration.optional(m)==null);
    Files.write(lp.toPath(),(lh+"24 2.8 0.2 0.1\n70 2.8 0.6 0.3\n").getBytes("UTF-8"));
    AlphaLensCalibration lc=AlphaLensCalibration.optional(m);
    check(Math.abs(lc.gain(0,0)-(1.3+26.0/46*0.6))<1e-9);
    check(lc.gain(3,3)<lc.gain(0,0));
    check(AlphaLensCalibration.apply(40000,2)==65535);
    RawTools.writeEnhancedTiff(optical,rows,null,"test",null);
    java.awt.image.BufferedImage oi=javax.imageio.ImageIO.read(optical);
    check(oi!=null&&oi.getRaster().getSample(0,0,1)>image.getRaster().getSample(0,0,1));
    check(Arrays.equals(original,Files.readAllBytes(raw.toPath())));
    File geometric=dir.resolve("geometry.TIF").toFile();
    try {
     String v2=lh.replace("ALPHA-LENS-1","ALPHA-LENS-2");
     Files.write(lp.toPath(),(v2+"50 2.8 0 0 -0.2 0.02 -0.02\n").getBytes("UTF-8"));
     RawTools.writeEnhancedTiff(geometric,rows,null,"test",null);
     java.awt.image.BufferedImage gi=javax.imageio.ImageIO.read(geometric);
     check(gi!=null&&gi.getWidth()==8&&gi.getHeight()==8);
     check(gi.getRaster().getSample(0,0,1)!=image.getRaster().getSample(0,0,1));
     check(Arrays.equals(original,Files.readAllBytes(raw.toPath())));
     Files.write(lp.toPath(),(v2+"50 2.8 0 0 0.9 0 0\n").getBytes("UTF-8"));
     try {RawTools.writeEnhancedTiff(cancel,rows,null,"test",null);throw new AssertionError();}catch(IOException expected){}check(!cancel.exists());
    } finally {geometric.delete();}
    String v3=lh.replace("ALPHA-LENS-1","ALPHA-LENS-3");
    Files.write(lp.toPath(),(v3+"24 2 0 0 0 0 0 0\n70 2 0.4 0 0 0 0 0.4\n24 4 0.4 0 0 0 0 0.4\n70 4 0.8 0 0 0 0 0.8\n").getBytes("UTF-8"));
    AlphaLensCalibration interpolated=AlphaLensCalibration.optional(m);
    double expectedCorner=0.4*26/46+0.4*0.4;
    check(Math.abs(interpolated.corner-expectedCorner)<1e-9);
    check(Math.abs(interpolated.gain(0,0)-1-expectedCorner)<1e-9);
    RawTools.writeFilteredTiff(cancel,rows,null,"test",null,AlphaRgbRows.Strength.DETAIL);
    check(javax.imageio.ImageIO.read(cancel)!=null);cancel.delete();
    Files.write(lp.toPath(),(v3+"24 2 0 0 0 0 0 0\n70 2 0 0 0 0 0 0\n24 4 0 0 0 0 0 0\n").getBytes("UTF-8"));
    try {AlphaLensCalibration.optional(m);throw new AssertionError();}catch(IOException expectedError){}check(true);
    String v4=lh.replace("ALPHA-LENS-1","ALPHA-LENS-4");
    Files.write(lp.toPath(),(v4+"50 2.8 0 0 0 0 0 0 0.05\n").getBytes("UTF-8"));
    check(Math.abs(AlphaLensCalibration.optional(m).psf-0.05)<1e-9);
    RawTools.writeFilteredTiff(cancel,rows,null,"test",null,AlphaRgbRows.Strength.DETAIL);
    check(javax.imageio.ImageIO.read(cancel)!=null);cancel.delete();
    Files.write(lp.toPath(),(v4+"50 2.8 0 0 0 0 0 0 0.09\n").getBytes("UTF-8"));
    try {AlphaLensCalibration.optional(m);throw new AssertionError();}catch(IOException expectedError){}check(true);
    for(String invalid:new String[]{lh+"24 2.8 0.2 0.1\n",lh+"50 4 0.2 0.1\n",lh+"50 2.8 NaN 0\n",lh.replace(lens,"wrong")+"50 2.8 0.2 0.1\n",lh+"50 2.8 0.2 0.1\n50 2.8 0.3 0.1\n"}){
     Files.write(lp.toPath(),invalid.getBytes("UTF-8"));
     try {RawTools.writeEnhancedTiff(cancel,rows,null,"test",null);throw new AssertionError();}catch(IOException expected){}check(!cancel.exists());
    }
   } finally {lp.delete();optical.delete();}
   rows.meta().cropW=9;try {RawTools.writeEnhancedTiff(cancel,rows,null,"test",null);throw new AssertionError();}catch(IOException expected){} check(!cancel.exists());
  } finally {rows.close();out.delete();raw.delete();cancel.delete();dir.toFile().delete();}
  System.out.println("AlphaEnhancedTiff: 42 checks passed");
 }
}
