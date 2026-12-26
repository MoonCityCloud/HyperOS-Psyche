package com.mi.device.psyche.internal;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Log;
import android.util.SparseArray;
import java.nio.ByteBuffer;
import java.io.InputStream;
import java.io.ByteArrayInputStream;

/** Device adapter for the JPEG still path in Mi Camera 680035202. Retain unchanged input for EXIF and ordinary saves. */
public final class Frame49 {
 public static SparseArray<String[]> model(){
  SparseArray<String[]> map=new SparseArray<>(1);
  map.put(0,new String[]{"XIAOMI","12X"});
  return map;
 }
 public static SparseArray<Float[]> zoom(){
  SparseArray<Float[]> map=new SparseArray<>();
  map.put(163,new Float[]{.6f,1f,2f});
  map.put(162,new Float[]{.6f,1f,2f});
  return map;
 }
 public static boolean isJpeg(byte[] data){return data!=null&&data.length>=12&&data[0]==-1&&data[1]==-40&&data[2]==-1;}
 public static byte[] convert(byte[] data,int width,int height,ClassLoader loader){
  BitmapFactory.Options o=new BitmapFactory.Options();
  o.inJustDecodeBounds=true;
  BitmapFactory.decodeByteArray(data,0,data.length,o);
  int w=o.outWidth,h=o.outHeight;
  if(!"image/jpeg".equals(o.outMimeType) || w<2 || h<2 || Math.max(w,h)>4096 || w*h>13200000 || ((w|h)&1)!=0)return data;
  Log.i("Psyche49","JPEG dimensions "+w+"x"+h+" target="+width+"x"+height);
  if(width!=w||height!=h)return data;
  o.inJustDecodeBounds=false;o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
  Bitmap bitmap=BitmapFactory.decodeByteArray(data,0,data.length,o);
  if(bitmap==null)return data;
  try{
   if(bitmap.getWidth()!=w||bitmap.getHeight()!=h)return data;
   byte[] dst=new byte[w*h*3/2];
   boolean nativeOk=false;
   try{
    Class<?> lib=Class.forName("com.xiaomi.libyuv.YuvUtils",true,loader);
    nativeOk=((Integer)lib.getMethod("BitmapToI420",Bitmap.class,byte[].class).invoke(null,bitmap,dst))==0;
   }catch(ReflectiveOperationException|RuntimeException|LinkageError e){nativeOk=false;}
   if(!nativeOk)cpu(bitmap,w,h,dst);
   Log.i("Psyche49","JPEG to I420 "+w+"x"+h+" native="+nativeOk);
   return dst;
  }finally{bitmap.recycle();}
 }
 // BT.601 limited range, 2x2 chroma sampling, two scanlines of scratch.
 private static void cpu(Bitmap b,int w,int h,byte[] a){
  int[] px=new int[w*2];int u=w*h,v=u+u/4;
  for(int y=0;y<h;y+=2){
   b.getPixels(px,0,w,0,y,w,2);
   for(int x=0;x<w;x+=2){
    int r=0,g=0,blue=0;
    for(int i=0;i<4;i++){
     int j=x+(i&1)+(i>1?w:0),p=px[j],rr=p>>16&255,gg=p>>8&255,bb=p&255;
     a[y*w+j]=(byte)(16+((66*rr+129*gg+25*bb+128)>>8));
     r+=rr;g+=gg;blue+=bb;
    }
    a[u++]=(byte)(128+((-38*r-74*g+112*blue+512)>>10));
    a[v++]=(byte)(128+((112*r-94*g-18*blue+512)>>10));
   }
  }
 }
}
// SPDX-License-Identifier: Apache-2.0
