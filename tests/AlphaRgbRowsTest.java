package com.github.ronyx2.omkamera;
import java.io.*;
import java.util.*;
public class AlphaRgbRowsTest {
 static void check(boolean b){if(!b)throw new AssertionError();}
 static byte[] row(int... values){byte[] b=new byte[values.length*6];for(int x=0;x<values.length;x++)for(int c=0;c<6;c+=2){b[x*6+c]=(byte)values[x];b[x*6+c+1]=(byte)(values[x]>>8);}return b;}
 static int value(byte[] b,int x){return (b[x*6]&255)|((b[x*6+1]&255)<<8);}
 static List<byte[]> run(AlphaRgbRows.Strength s,byte[]... rows)throws IOException{List<byte[]> out=new ArrayList<>();AlphaRgbRows f=new AlphaRgbRows(rows[0].length/6,rows.length,s,(b,n)->out.add(b.clone()));for(byte[] b:rows)f.write(b,b.length);f.finish();return out;}
 public static void main(String[] args)throws Exception{
  byte[] flat=row(10000,10000,10000);check(Arrays.equals(flat,run(AlphaRgbRows.Strength.CLEAN,flat).get(0)));
  byte[] edge=row(1000,1000,50000,50000);check(Arrays.equals(edge,run(AlphaRgbRows.Strength.DETAIL,edge,edge,edge).get(1)));
  byte[] base=row(10000,10000,10000), noisy=row(10000,10600,10000);
  List<byte[]> clean=run(AlphaRgbRows.Strength.CLEAN,base,noisy,base);check(clean.size()==3 && value(clean.get(1),1)<10600 && value(clean.get(1),1)>=10000);
  check(value(clean.get(1),1)<=value(run(AlphaRgbRows.Strength.DETAIL,base,noisy,base).get(1),1));
  byte[] step=row(10000,12000,14000);for(byte[] b:run(AlphaRgbRows.Strength.DETAIL,step,step))for(int x=0;x<3;x++)check(value(b,x)>=10000&&value(b,x)<=14000);
  AlphaRgbRows f=new AlphaRgbRows(3,2,AlphaRgbRows.Strength.CLEAN,(b,n)->{});f.write(base,base.length);try{f.finish();throw new AssertionError();}catch(IOException expected){}
  try{f.write(base,1);throw new AssertionError();}catch(IOException expected){}
  check(AlphaRgbRows.attenuation(2.8,100)==1);
  check(AlphaRgbRows.attenuation(16,3200)==0.25);
  check(AlphaRgbRows.attenuation(0,0)==1);
  List<byte[]> psfOut=new ArrayList<>();AlphaRgbRows psf=new AlphaRgbRows(3,3,AlphaRgbRows.Strength.DETAIL,(b,n)->psfOut.add(b.clone()),0,2.8,100,.05);
  byte[] gradient=row(10000,13000,14000);for(int i=0;i<3;i++)psf.write(gradient,gradient.length);psf.finish();
  check(psfOut.size()==3&&value(psfOut.get(1),1)>13000&&value(psfOut.get(1),1)<=14000);
  List<byte[]> flatOut=new ArrayList<>();AlphaRgbRows pf=new AlphaRgbRows(3,1,AlphaRgbRows.Strength.DETAIL,(b,n)->flatOut.add(b.clone()),0,2.8,100,.05);pf.write(flat,flat.length);pf.finish();check(Arrays.equals(flat,flatOut.get(0)));
  System.out.println("AlphaRgbRows: 12 checks passed");
 }
}
