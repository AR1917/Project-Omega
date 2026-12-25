package com.github.ronyx2.omkamera;
import java.io.*;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.*;
import java.util.Arrays;
public final class AlphaSprint9Test {
 static int checks;
 static void c(boolean b){if(!b)throw new AssertionError("check "+(checks+1));checks++;}
 public static void main(String[] args)throws Exception{
  c(RawFile.validBayer(new int[]{0,1,1,2}));c(RawFile.validBayer(new int[]{2,1,1,0}));
  c(RawFile.validBayer(new int[]{1,0,2,1}));c(RawFile.validBayer(new int[]{1,2,0,1}));
  c(!RawFile.validBayer(new int[]{0,2,1,1}));c(!RawFile.validBayer(new int[]{0,1,1,3}));
  c(!RawFile.validBayer(new int[]{0,1,1,255}));c(!RawFile.validBayer(null));
  c(RawFile.validCalibration(new int[]{512,513,514,515},16383));c(!RawFile.validCalibration(new int[]{0,1,2,3},3));
  c(!RawFile.validCalibration(new int[]{-1,0,1,2},4095));c(!RawFile.validCalibration(new int[]{0,0,0,0},65536));
  Path dir=Files.createTempDirectory("alpha9");
  try{
   File f=dir.resolve("synthetic.ARW").toFile();byte[] original=AlphaSprint8Test.fixture(0x02010100,256,1,42,1500);Files.write(f.toPath(),original);
   RawValidate.Result r=RawValidate.validate(f);
   c(r.w==8&&r.h==8&&r.compression==1);c(r.hash.length()==64&&r.pixels.length()==64);
   for(int i=0;i<4;i++)c(r.counts[i]==16&&r.min[i]==1500&&r.max[i]==1500&&r.sum[i]==24000&&r.clipped[i]==0&&r.blackOrBelow[i]==0);
   c(Arrays.equals(original,Files.readAllBytes(f.toPath())));
   c(RawValidate.validate(f).pixels.equals(r.pixels));
   byte[] sony=original.clone();
   ByteBuffer tags=ByteBuffer.wrap(sony).order(ByteOrder.LITTLE_ENDIAN);
   tags.putShort(8,(short)4);
   tags.position(46);
   AlphaSprint8Test.entry(tags,0xc634,1,4,192);
   tags.putInt(0);
   Files.write(f.toPath(),sony);
   c(RawValidate.validate(f).pixels.equals(r.pixels));
   tags.putInt(54,sony.length);
   Files.write(f.toPath(),sony);
   try{RawValidate.validate(f);throw new AssertionError("invalid private pointer accepted");}catch(IOException expected){c(expected.getMessage().contains("private directory"));}
   c(r.toString().contains("provenance=unverified"));
   File bad=dir.resolve("invalid.ARW").toFile();Files.write(bad.toPath(),AlphaSprint8Test.fixture(0x03010100,256,1,42,1500));
   try{RawValidate.validate(bad);throw new AssertionError("invalid CFA accepted");}catch(IOException expected){c(expected.getMessage().contains("CFA"));}
   byte[] wrong=original.clone();wrong[177]='3';Files.write(bad.toPath(),wrong);
   try{RawValidate.validate(bad);throw new AssertionError("wrong model accepted");}catch(IOException expected){c(expected.getMessage().contains("camera metadata"));}
  }finally{for(File f:dir.toFile().listFiles())f.delete();dir.toFile().delete();}
  System.out.println("AlphaSprint9Test: "+checks+" checks passed");
 }
}
