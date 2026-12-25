package com.github.ronyx2.omkamera;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;

public final class AlphaSprint8Test {
 static int checks;
 static void c(boolean ok){if(!ok)throw new AssertionError("check "+(checks+1));checks++;}
 interface Action {void run() throws Exception;}
 static void reject(Action a)throws Exception{try{a.run();throw new AssertionError("expected IOException at "+(checks+1));}catch(IOException expected){checks++;}}
 static void entry(ByteBuffer b,int tag,int type,int count,int val){b.putShort((short)tag).putShort((short)type).putInt(count).putInt(val);}
 // Synthetic contiguous, uncompressed TIFF/ARW layout with an explicit sensor identity.
 static byte[] fixture(int cfa, int offset, int stripCount, int magic, int value) {
  ByteBuffer b=ByteBuffer.allocate(256+8*8*2).order(ByteOrder.LITTLE_ENDIAN);
  b.put((byte)'I').put((byte)'I').putShort((short)magic).putInt(8);
  b.putShort((short)3);entry(b,0x010f,2,5,160);entry(b,0x0110,2,9,170);entry(b,0x014a,4,1,64);b.putInt(0);
  b.position(64);b.putShort((short)7);
  entry(b,0x100,4,1,8);entry(b,0x101,4,1,8);entry(b,0x102,3,1,16);entry(b,0x103,3,1,1);entry(b,0x111,4,stripCount,offset);entry(b,0x117,4,1,128);entry(b,0x828e,1,4,cfa);b.putInt(0);
  b.position(160);b.put(new byte[]{'S','O','N','Y',0});b.position(170);b.put(new byte[]{'I','L','C','E','-','7','M','2',0});
  b.position(256);for(int i=0;i<64;i++)b.putShort((short)value);
  return b.array();
 }
 static File write(Path root,String name,byte[] data)throws IOException{File f=root.resolve(name).toFile();Files.write(f.toPath(),data);return f;}
 public static void main(String[] a)throws Exception{
  Path root=Files.createTempDirectory("alpha-s8");RawFile.useNative=false;
  try{
   final int bayer=0x02010100;
   byte[] original=fixture(bayer,256,1,42,1000);
   File first=write(root,"a.ARW",original), second=write(root,"b.ARW",fixture(bayer,256,1,42,2000));
   File badMagic=write(root,"bad-magic.ARW",fixture(bayer,256,1,43,1000));
   File badOffset=write(root,"bad-offset.ARW",fixture(bayer,0,1,42,1000));
   File badStrip=write(root,"bad-strip.ARW",fixture(bayer,256,2,42,1000));
   File shortFile=write(root,"short.ARW",Arrays.copyOf(original,original.length-1));
   reject(()->new RawFile(badMagic));reject(()->new RawFile(badOffset));reject(()->new RawFile(badStrip));reject(()->new RawFile(shortFile));
   byte[] badPointer=original.clone();ByteBuffer.wrap(badPointer).order(ByteOrder.LITTLE_ENDIAN).putInt(10+2*12+4,0);
   File badPtr=write(root,"bad-pointer.ARW",badPointer);reject(()->new RawFile(badPtr));
   c(!RawFile.validDimensions(100,100,101,100));c(!RawFile.validDimensions(100,100,100,101));
   RawFile r=new RawFile(first), t=new RawFile(second);
   try{
    int[] row=new int[8];r.readRow(0,row);c(row[0]==1000 && row[7]==1000);
    reject(()->r.readRow(-1,new int[8]));reject(()->r.readRow(8,new int[8]));
    reject(()->r.readRow(0,new int[7]));reject(()->r.readBand(7,2,new int[16]));
    reject(()->r.readBand(0,2,new int[15]));reject(()->r.combineBand(0,1,new int[8],2));
    c(RawTools.stackCompatible(r,t));t.cropX++;c(!RawTools.stackCompatible(r,t));t.cropX--;
    t.model="ILCE-7M3";c(!RawTools.stackCompatible(r,t));t.model=r.model;
    t.cfa[0]=2;c(!RawTools.stackCompatible(r,t));t.cfa[0]=0;
    t.black[1]++;c(!RawTools.stackCompatible(r,t));t.black[1]--;
    t.bitsPerSample=14;c(!RawTools.stackCompatible(r,t));
    c(r.num(new RawFile.Entry(1,4,1,new byte[1]),0,77)==77);
    c(r.rational(new RawFile.Entry(1,5,1,new byte[4]),0)==null);
   }finally{r.close();t.close();}
   File otherCfa=write(root,"other-cfa.ARW",fixture(0x00010102,256,1,42,2000));
   reject(()->RawTools.combine(Arrays.asList(first,otherCfa),RawTools.Mode.MEAN));
   reject(()->RawTools.combine(Arrays.asList(first,first),RawTools.Mode.SUM));
   reject(()->RawTools.combine(Collections.nCopies(4097,first),RawTools.Mode.SUM));
   RawTools.Rows sum=RawTools.combine(Arrays.asList(first,second),RawTools.Mode.SUM);
   try{
    int[] row=new int[8];int[] black=sum.meta().black;
    black[0]=400;black[1]=500;black[2]=600;black[3]=700;
    sum.row(0,row);c(row[0]==2600&&row[1]==2500&&row[6]==2600&&row[7]==2500);
    sum.row(1,row);c(row[0]==2400&&row[1]==2300&&row[6]==2400&&row[7]==2300);
    c(RawTools.sumSample(10,2,500,16383)==0);c(RawTools.sumSample(40000,2,500,16383)==16383);
   }finally{sum.close();}
   RawTools.Rows mean=RawTools.combine(Arrays.asList(first,second),RawTools.Mode.MEAN);
   try{int[] row=new int[8];mean.row(2,row);c(row[0]==1500&&row[7]==1500);}finally{mean.close();}
   RawTools.Rows src=RawTools.single(new RawFile(first));
   try{
    File dng=root.resolve("out.DNG").toFile(), tif=root.resolve("out.TIF").toFile(), png=root.resolve("out.PNG").toFile();
    RawTools.writeDng(dng,src,null,"test","a.ARW",null);
    RawTools.writeTiff(tif,src,null,"test",null);RawTools.writePng(png,src,null,"test",null);
    c(dng.length()>128 && javax.imageio.ImageIO.read(tif)!=null && javax.imageio.ImageIO.read(png)!=null);
    byte[] dngBytes=Files.readAllBytes(dng.toPath()),tifBytes=Files.readAllBytes(tif.toPath()),pngBytes=Files.readAllBytes(png.toPath());
    reject(()->RawTools.writeDng(dng,src,null,"test","a.ARW",null));
    reject(()->RawTools.writeTiff(tif,src,null,"test",null));reject(()->RawTools.writePng(png,src,null,"test",null));
    c(Arrays.equals(dngBytes,Files.readAllBytes(dng.toPath()))&&Arrays.equals(tifBytes,Files.readAllBytes(tif.toPath()))&&Arrays.equals(pngBytes,Files.readAllBytes(png.toPath())));
    reject(()->RawTools.writeDng(first,src,null,"test","a.ARW",null));
    reject(()->RawTools.writeTiff(first,src,null,"test",null));reject(()->RawTools.writePng(first,src,null,"test",null));
    c(Arrays.equals(original,Files.readAllBytes(first.toPath())));
    File canceled=root.resolve("cancel.DNG").toFile();reject(()->RawTools.writeDng(canceled,src,null,"test",null,(x,y)->false));c(!canceled.exists());
    reject(()->RawTools.writeTiff(canceled,src,null,"test",(x,y)->false));c(!canceled.exists());
    reject(()->RawTools.writePng(canceled,src,null,"test",(x,y)->false));c(!canceled.exists());
   }finally{src.close();}
   AlphaSubject.Face old=new AlphaSubject.Face(3,90,0,0,100,100,true), move=new AlphaSubject.Face(3,90,20,0,120,100,true), recycled=new AlphaSubject.Face(3,80,300,0,400,100,true), better=new AlphaSubject.Face(4,100,0,0,100,100,true);
   c(AlphaMotion.sameTrack(old,move));c(AlphaMotion.speed(old,0,move,100)==2);
   c(!AlphaMotion.sameTrack(old,recycled));c(Double.isNaN(AlphaMotion.speed(old,0,recycled,100)));c(AlphaMotion.predict(old,0,recycled,100,50)==null);
   AlphaPortraitState portrait=new AlphaPortraitState();long token=portrait.start();
   portrait.update(token,new AlphaSubject.Face[]{old},100);
   portrait.update(token,new AlphaSubject.Face[]{recycled,better},200);
   c(portrait.get(200).face==better);c(Double.isNaN(portrait.get(200).speed));
  }finally{for(File f:root.toFile().listFiles())f.delete();root.toFile().delete();}
  System.out.println("AlphaSprint8Test: "+checks+" checks passed");
 }
}
