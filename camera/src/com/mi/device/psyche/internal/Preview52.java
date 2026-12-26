package com.mi.device.psyche.internal;
import android.app.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.hardware.camera2.CaptureResult;
import android.os.*;
import android.util.Log;
import android.view.*;
import android.widget.TextView;
import java.lang.reflect.Method;
import java.util.Locale;

/** One non-interactive meter in the camera's own preview. Only classic frame templates with EXIF enabled. */
public final class Preview52 implements Application.ActivityLifecycleCallbacks,Runnable {
 private static Preview52 registration;
 private final Handler main=new Handler(Looper.getMainLooper());
 private Activity activity;
 private ViewGroup root;
 private TextView line;
 private int zoomId,buttonId,tries;
 private String lastStatus="";
 private final int[] a=new int[2],b=new int[2];
 public static synchronized void init(){
  if(registration!=null)return;
  try{
   if(!"com.android.camera".equals(Application.getProcessName()))return;
   Application app=(Application)Class.forName("android.app.ActivityThread").getMethod("currentApplication").invoke(null);
   if(app==null||!"com.android.camera".equals(app.getPackageName())||app.getPackageManager().getPackageInfo(app.getPackageName(),0).getLongVersionCode()!=680035202L)return;
   registration=new Preview52();
   app.registerActivityLifecycleCallbacks(registration);
   Log.i("Psyche52","camera preview registered");
  }catch(Exception|LinkageError err){Log.w("Psyche52","preview unavailable "+err.getClass().getSimpleName());}
 }
 private static Object call(Object obj,String name)throws Exception{
  Method m=obj.getClass().getMethod(name);
  m.setAccessible(true);return m.invoke(obj);
 }
 private void status(String s){if(!s.equals(lastStatus)){Log.i("Psyche52",s);lastStatus=s;}}
 public void onActivityResumed(Activity x){
  if(!"com.android.camera.Camera".equals(x.getClass().getName()))return;
  detach();activity=x;tries=0;main.postDelayed(this,750);
 }
 public void onActivityPaused(Activity x){if(x==activity)detach();}
 public void onActivityDestroyed(Activity x){if(x==activity)detach();}
 public void onActivityStopped(Activity x){if(x==activity)detach();}
 public void onActivityCreated(Activity x,Bundle state){}
 public void onActivityStarted(Activity x){}
 public void onActivitySaveInstanceState(Activity x,Bundle state){}
 private void hide(){if(root!=null&&line!=null)root.getOverlay().remove(line);line=null;}
 private void detach(){main.removeCallbacks(this);hide();root=null;activity=null;lastStatus="";}
 public void run(){
  if(activity==null)return;
  try{if(!refresh())hide();}
  catch(Exception|LinkageError|AssertionError ex){
   hide();status("meter unavailable "+ex.getClass().getSimpleName()+" "+(ex instanceof NoSuchMethodException?ex.getMessage():""));
   if(++tries>=5){detach();return;}
  }
  if(activity!=null)main.postDelayed(this,line==null?650:350);
 }
 private boolean refresh()throws Exception{
  Activity act=activity;
  if(act.isDestroyed()||act.isFinishing()||!act.hasWindowFocus())return false;
  ClassLoader cl=act.getClassLoader();
  if(root==null){
   root=act.findViewById(android.R.id.content);
   zoomId=act.getResources().getIdentifier("zoom_toggle_button_layout","id",act.getPackageName());
   buttonId=act.getResources().getIdentifier("shutter_button","id",act.getPackageName());
  }
  if(root==null||!root.isShown())return false;
  View zoom=root.findViewById(zoomId),shoot=root.findViewById(buttonId);
  if(zoom==null||shoot==null||!zoom.isShown()||!shoot.isShown()||zoom.getAlpha()<.95f||zoom.getWidth()==0)return false;
  if(Class.forName("com.android.camera.module.g0",false,cl).getField("a").getInt(null)!=163)return false;
  Object manager=Class.forName("U8.d",true,cl).getMethod("b").invoke(null);
  if(manager==null||!Boolean.TRUE.equals(call(manager,"g")))return false;
  Object wm=call(manager,"a");
  if(wm==null)return false;
  String style=(String)call(wm,"V");
  if(!"17".equals(style)&&!"21".equals(style))return false;
  Object pref=call(wm,"N");
  if(pref!=null&&Boolean.FALSE.equals(call(pref,"g")))return false;
  Object module=call(act,"f2");
  if(module==null)return false;
  Object camera=call(call(module,"getCameraManager"),"T");
  if(camera==null)return false;
  CaptureResult r=(CaptureResult)call(camera,"B");
  if(r==null){status("no preview result");return false;}
  Long exposure=r.get(CaptureResult.SENSOR_EXPOSURE_TIME);
  Integer iso=r.get(CaptureResult.SENSOR_SENSITIVITY);
  Float aperture=r.get(CaptureResult.LENS_APERTURE),focal=r.get(CaptureResult.LENS_FOCAL_LENGTH);
  if(exposure==null||exposure<=0||iso==null||iso<=0)return false;
  Integer boost=r.get(CaptureResult.CONTROL_POST_RAW_SENSITIVITY_BOOST);
  if(boost!=null&&boost>0)iso=Math.round(iso*(boost/100f));
  float z=Lens52.ratio(cl);
  int mm=focal!=null?Lens52.equivalent(focal,z):0;
  String speed=exposure<1000000000L?"1/"+Math.round(1e9/exposure)+"s":String.format(Locale.ROOT,"%.2fs",exposure/1e9);
  String value=(mm>0?mm+"mm    ":"")+(aperture!=null&&aperture>0?"f/"+aperture+"    ":"")+speed+"    ISO"+iso;
  zoom.getLocationInWindow(a);root.getLocationInWindow(b);
  float density=act.getResources().getDisplayMetrics().density;
  if(line==null){
   line=new TextView(act);
   line.setSingleLine(true);line.setTextColor(Color.WHITE);line.setTextSize(12);
   line.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
   line.setGravity(Gravity.CENTER);line.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
   GradientDrawable bg=new GradientDrawable();bg.setColor(0x73000000);bg.setCornerRadius(density*16);line.setBackground(bg);
   int dx=(int)(density*12),dy=(int)(density*5);line.setPadding(dx,dy,dx,dy);
   root.getOverlay().add(line);
  }
  if(!value.contentEquals(line.getText()))line.setText(value);
  line.measure(View.MeasureSpec.makeMeasureSpec(root.getWidth()*72/100,View.MeasureSpec.AT_MOST),0);
  int w=line.getMeasuredWidth(),h=line.getMeasuredHeight();
  int left=(root.getWidth()-w)/2,bottom=a[1]-b[1]-(int)(density*7);
  if(bottom<h||bottom>root.getHeight())return false;
  line.layout(left,bottom-h,left+w,bottom);
  tries=0;status("meter style="+style+" zoom="+z+" mm="+mm);
  return true;
 }
}
// SPDX-License-Identifier: Apache-2.0
