package Sh;
import android.hardware.camera2.*;
import android.media.ExifInterface;
import android.util.Log;
import java.lang.ref.WeakReference;
import java.io.ByteArrayInputStream;
import java.nio.ByteBuffer;
import java.lang.reflect.Method;
import java.util.ArrayList;
public final class Link50 {
 private static final ThreadLocal<WeakReference<D>> local=new ThreadLocal<>();
 private static final ArrayList<Link50> pending=new ArrayList<>();
 private final WeakReference<D> src;
 private final WeakReference<h> holder;
 private final WeakReference<TotalCaptureResult> initial;
 private Link50(D d,h target){src=new WeakReference<>(d);holder=new WeakReference<>(target);initial=new WeakReference<>(target.b);}
 static void begin(D d){local.set(new WeakReference<>(d));}
 static void pair(h target){
  WeakReference<D> ref=local.get();
  local.remove();
  D d=ref==null?null:ref.get();
  if(d==null||target.b==null)return;
  synchronized(pending){
   while(pending.size()>=24)pending.remove(0);
   pending.add(new Link50(d,target));
  }
 }
 public static void size(xp.a owner){
  // The JPEG is attached to SourceData immediately before fillJpegData logs getSize().
  // Use object identity, never queue order or time to choose the matching still result.
  D src=null;h dst=null;TotalCaptureResult old=null;
  synchronized(pending){
   for(int j=pending.size()-1;j>=0;--j){
    Link50 l=pending.get(j);D d=l.src.get();h r=l.holder.get();
    if(d==null||r==null||r.b!=l.initial.get()||r.a!=null){pending.remove(j);continue;}
    Vh.e buffer=d.i;
    if(buffer==null||!buffer.a()||buffer.b()!=owner)continue;
    pending.remove(j);src=d;dst=r;old=r.b;break;
   }
  }
  if(dst==null)return;
  try{
   ByteBuffer data=owner.duplicateBuffer();
   if(data.remaining()<12||data.get(data.position())!=-1||data.get(data.position()+1)!=-40)return;
   byte[] bytes=new byte[Math.min(data.remaining(),131072)];data.get(bytes);
   ExifInterface ex=new ExifInterface(new ByteArrayInputStream(bytes));
   int ori=ex.getAttributeInt(ExifInterface.TAG_ORIENTATION,0);
   int rotation=ori==6?90:ori==8?270:ori==3?180:ori==1?0:src.d;
   int iso=ex.getAttributeInt(ExifInterface.TAG_ISO_SPEED_RATINGS,0);
   double t=ex.getAttributeDouble(ExifInterface.TAG_EXPOSURE_TIME,0);
   float aperture=(float)ex.getAttributeDouble(ExifInterface.TAG_F_NUMBER,0);
   float focal=(float)ex.getAttributeDouble(ExifInterface.TAG_FOCAL_LENGTH,0);
   Class<?> cl=Class.forName("android.hardware.camera2.impl.CameraMetadataNative");
   Object m=cl.getConstructor().newInstance();
   Method set=cl.getMethod("set",CaptureResult.Key.class,Object.class);
   set.invoke(m,CaptureResult.CONTROL_CAPTURE_INTENT,Integer.valueOf(2));
   if(rotation>=0&&rotation<360&&rotation%90==0)set.invoke(m,CaptureResult.JPEG_ORIENTATION,Integer.valueOf(rotation));
   if(t>0&&t<=600)set.invoke(m,CaptureResult.SENSOR_EXPOSURE_TIME,Long.valueOf(Math.round(t*1000000000.0)));
   if(iso>0)set.invoke(m,CaptureResult.SENSOR_SENSITIVITY,Integer.valueOf(iso));
   if(aperture>0)set.invoke(m,CaptureResult.LENS_APERTURE,Float.valueOf(aperture));
   if(focal>0)set.invoke(m,CaptureResult.LENS_FOCAL_LENGTH,Float.valueOf(focal));
   TotalCaptureResult r=TotalCaptureResult.class.getConstructor(cl,int.class).newInstance(m,-1);
   if(dst.b==old&&dst.a==null){
    dst.b=r;
    com.mi.device.psyche.internal.Lens52.note(src.i,focal,ex.getAttributeInt("FocalLengthIn35mmFilm",0));
    Log.i("Psyche50","JPEG metadata matched rotation="+rotation+" requested="+src.d+" exposureNs="+Math.round(t*1000000000.0)+" ISO="+iso+" f="+aperture);
   }
  }catch(Exception|LinkageError|AssertionError e){Log.w("Psyche50","JPEG metadata read failed "+e.getClass().getName());}
 }
}
// SPDX-License-Identifier: Apache-2.0
