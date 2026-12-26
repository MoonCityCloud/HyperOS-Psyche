package com.mi.device.psyche.internal;
import java.util.*;
import java.lang.ref.WeakReference;
import android.util.Log;
public final class Lens52 {
 private static final Map<Vh.e,Short> samples=Collections.synchronizedMap(new WeakHashMap<>());
 private static final ThreadLocal<WeakReference<Object>> current=new ThreadLocal<>();
 public static float ratio(ClassLoader l){
  try {
   Class<?> prefs=Class.forName("com.android.camera.data.data.k",true,l);
   return (Float)prefs.getMethod("O",int.class).invoke(null,163);
  }catch(Exception|LinkageError err){return 0;}
 }
 public static int equivalent(float focal,float zoom){
  // Based on this phone's camera2 physicalSize and physical focal length. No guessed lens on unknown modules.
  if(!Float.isFinite(focal)||!Float.isFinite(zoom))return 0;
  double diag;double crop=1;
  if(Math.abs(focal-5.59)<.03 && zoom>=1&&zoom<=10.01){diag=Math.hypot(8.192,6.144);crop=zoom;}
  else if(Math.abs(focal-2.13)<.03 && zoom>=.58&&zoom<1){diag=Math.hypot(4.71296,3.4944);crop=Math.max(1,zoom/.6);}
  else if(Math.abs(focal-3.26)<.03 && zoom==1){diag=Math.hypot(4.582656,3.436992);}
  else return 0;
  return (int)Math.round(Math.hypot(36,24)*focal*crop/diag);
 }
 public static void note(Vh.e raw,float physical,int mm){
  float z=ratio(raw.getClass().getClassLoader());
  int value=mm>0?mm:equivalent(physical,z);
  Log.i("Psyche52","still zoom="+z+" focal="+physical+" mm="+value);
  if(value>0&&value<1000)samples.put(raw,(short)value);
 }
 public static void transfer(Vh.e raw,Vh.e prepared){
  Short value=samples.remove(raw);
  if(value!=null)samples.put(prepared,value);
 }
 public static void bind(Object param){
  current.set(new WeakReference<Object>(param));
 }
 public static void apply(xp.a owner){
  WeakReference<Object> ref=current.get();
  if(ref==null)return;
  Object wm=ref.get();
  if(wm==null){current.remove();return;}
  try{
   zi.e frame=(zi.e)wm.getClass().getField("b").get(wm);
   if(frame==null||frame.a==null||frame.a.b()!=owner)return;
   current.remove();
   Short mm=samples.remove(frame.a);
   if(mm==null)return;
   java.lang.reflect.Field f=wm.getClass().getField("f");
   if(f.getShort(wm)<=0){f.setShort(wm,mm);Log.i("Psyche52","restored watermark mm="+mm);}
  }catch(Exception|LinkageError ex){current.remove();Log.w("Psyche52","metadata unavailable "+ex.getClass().getName());}
 }
 public static boolean eq(Object a,Object b){return Objects.equals(a,b);}
 public static void require(Object a,String detail){Objects.requireNonNull(a,detail);}
}
// SPDX-License-Identifier: Apache-2.0
