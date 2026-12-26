package com.mi.device.psyche.internal;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.TotalCaptureResult;
import android.util.Log;
/** Missing result on the 6.8 JPEG still-capture watermark path.
 * Do not synthesize exposure, ISO, location, orientation, timestamps or lens information. */
public final class Watermark47 {
 private static boolean jpegCaller() {
   for (StackTraceElement x : Thread.currentThread().getStackTrace()) {
     if ("l9.j1".equals(x.getClassName()) && "m".equals(x.getMethodName())) return true;
   }
   return false;
 }
 public static TotalCaptureResult absent() {
   if (!jpegCaller()) return null;
   try {
     Class<?> cl=Class.forName("android.hardware.camera2.impl.CameraMetadataNative");
     Object m=cl.getConstructor().newInstance();
     cl.getMethod("set",CaptureResult.Key.class,Object.class).invoke(m,CaptureResult.CONTROL_CAPTURE_INTENT,Integer.valueOf(CaptureResult.CONTROL_CAPTURE_INTENT_STILL_CAPTURE));
     TotalCaptureResult r=TotalCaptureResult.class.getConstructor(cl,int.class).newInstance(m,-1);
     Log.i("Psyche47","JPEG watermark: no sensor metadata, using capture intent only");
     return r;
   }catch (ReflectiveOperationException | RuntimeException | LinkageError | AssertionError e) {
     Log.w("Psyche47","Cannot build intent-only result: "+e.getClass().getName());
     return null;
   }
 }
}
// SPDX-License-Identifier: Apache-2.0
