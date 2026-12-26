package zi;
import java.nio.ByteBuffer;
import android.util.Log;
import com.mi.device.psyche.internal.Frame49;
/** Value object used by the 680035202 watermark renderer. Its input is always planar unless d==1. */
public final class e {
 public final Vh.e a;
 public final int b,c,d;
 public e(Vh.e raw,int width,int height,int kind){
  if(width<=0||height<=0)throw new IllegalArgumentException("width and height must large than 0");
  b=width;c=height;d=kind;
  a=kind==0&&raw!=null?prepare(raw,width,height):raw;
 }
 private static Vh.e wrap(Object buffer,ClassLoader loader)throws ReflectiveOperationException{
  return (Vh.e)Class.forName("Vh.f",true,loader).getMethod("a",Object.class).invoke(null,buffer);
 }
 private static Vh.e prepare(Vh.e raw,int w,int h){
  // The image wrapper is constructed for the watermark task only, never mutate the JPEG original.
  int size=raw.getSize();
  if(size==w*h*3/2)return raw;
  ClassLoader loader=raw.getClass().getClassLoader();
  try{
   byte[] original=raw.c();
   Log.i("Psyche49","watermark input "+raw.getClass().getName()+" capacity="+size+" length="+original.length+" jpeg="+Frame49.isJpeg(original));
   if(!Frame49.isJpeg(original))return raw;
   byte[] result=Frame49.convert(original,w,h,loader);
   if(result==original)return raw;
   Vh.e prepared=wrap(result,loader);
   com.mi.device.psyche.internal.Lens52.transfer(raw,prepared);
   return prepared;
  }catch(ReflectiveOperationException|RuntimeException|LinkageError ex){
   Log.e("Psyche49","input adapter "+ex.getClass().getName());
   return raw;
  }
 }
 public final Vh.e a(int quality){
  if(d==1)return a;
  if(quality<0||quality>100)throw new IllegalArgumentException("quality must be 0..100");
  ClassLoader loader=a.getClass().getClassLoader();
  try{
   Class<?> j=Class.forName("com.xiaomi.gl.texture.Jpeg",true,loader);
   if(a.a()){
    ByteBuffer direct=a.b().duplicateBuffer();
    Object res=j.getMethod("i420CompressToJpeg",ByteBuffer.class,int.class,int.class,int.class).invoke(null,direct,b,c,quality);
    if(res!=null)return wrap(res,loader);
   }
   return wrap(j.getMethod("i420CompressToJpeg",byte[].class,int.class,int.class,int.class).invoke(null,a.c(),b,c,quality),loader);
  }catch(ReflectiveOperationException ex){throw new IllegalStateException(ex);}
 }
}
// SPDX-License-Identifier: Apache-2.0
