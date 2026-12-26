package Sh;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.TotalCaptureResult;
import com.xiaomi.protocol.ICustomCaptureResult;
import java.util.Objects;
/** Xiaomi Camera 680035202 still task result holder. Keep public fields writable by capture callbacks. */
public final class h {
 public ICustomCaptureResult a;
 public TotalCaptureResult b;
 public CaptureResult c;
 public h(){this(null,null,null);}
 public h(ICustomCaptureResult custom, TotalCaptureResult total, CaptureResult preview){
   a=custom; b=total; c=preview;
   if(custom==null && total==null && preview==null) {b=com.mi.device.psyche.internal.Watermark47.absent();if(b!=null)Link50.pair(this);}
 }
 public boolean equals(Object o){
   if(o==this)return true;
   if(!(o instanceof h))return false;
   h r=(h)o;
   return Objects.equals(a,r.a)&&Objects.equals(b,r.b)&&Objects.equals(c,r.c);
 }
 public int hashCode(){return (Objects.hashCode(a)*31+Objects.hashCode(b))*31+Objects.hashCode(c);}
 public String toString(){return "ICaptureResult(customCaptureResult="+a+", totalCaptureResult="+b+", previewCaptureResult="+c+")";}
}
// SPDX-License-Identifier: Apache-2.0
