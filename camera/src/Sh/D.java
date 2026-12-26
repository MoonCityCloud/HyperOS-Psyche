package Sh;
import java.util.Objects;
/** Per-shot data carrier for com.android.camera version 680035202. */
public final class D {
 public int a,b,c,d,e;
 public long f,g,h;
 public Vh.e i;
 public int j;
 public boolean k;
 public int l;
 public D(){this(0);}
 public D(int flags){this(0,0,0,0,0,0,0,0,null,256,false,0);Link50.begin(this);}
 public D(int width,int height,int orientation,int jpegRotation,int angle,long stamp,long taken,long capture,Vh.e image,int format,boolean mode,int extra){
  a=width;b=height;c=orientation;d=jpegRotation;e=angle;f=stamp;g=taken;h=capture;i=image;j=format;k=mode;l=extra;
 }
 public boolean equals(Object other){
  if(this==other)return true;
  if(!(other instanceof D))return false;
  D o=(D)other;
  return a==o.a&&b==o.b&&c==o.c&&d==o.d&&e==o.e&&f==o.f&&g==o.g&&h==o.h&&Objects.equals(i,o.i)&&j==o.j&&k==o.k&&l==o.l;
 }
 public int hashCode(){
  int v=(((a*31+b)*31+c)*31+d)*31+e;
  v=((v*31+Long.hashCode(f))*31+Long.hashCode(g))*31+Long.hashCode(h);
  return ((v*31+Objects.hashCode(i))*31+j)*961+Boolean.hashCode(k)*31+l;
 }
 public String toString(){return "SourceData(width="+a+", height="+b+", orientation="+c+", jpegRotation="+d+", angleOfRation="+e+", timeStamp="+f+", dateTakenTime="+g+", captureTime="+h+", imageBuffer="+(i==null?0:i.getSize())+", outputFormat="+j+")";}
}
// SPDX-License-Identifier: Apache-2.0
