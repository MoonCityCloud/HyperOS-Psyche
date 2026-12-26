# SPDX-License-Identifier: Apache-2.0
"""Compile the old Camera2 constructor shim separately from the 6.8 library."""
from pathlib import Path
import struct,subprocess as sp,sys,zipfile,hashlib,json
root=Path(__file__).resolve().parents[1]

def build(tools,work):
 tools,work=Path(tools).resolve(),Path(work).resolve()
 cfg=json.loads((root/'configs/toolchain.json').read_text())
 for k in ('d8.jar','android.jar'):
  if hashlib.sha256((tools/k).read_bytes()).hexdigest()!=cfg[k]:raise ValueError(k)
 work.mkdir(parents=True,exist_ok=False)
 stubs=work/'stubs'
 sdk=tools/'android.jar'
 p='android.hardware.camera2.'
 group='StreamConfiguration[] c{0}, StreamConfigurationDuration[] d{0}, StreamConfigurationDuration[] e{0}, '
 definitions={'params.StreamConfigurationMap':'public StreamConfigurationMap('+''.join(group.format(n) for n in range(6))+'HighSpeedVideoConfiguration[] v,ReprocessFormatsMap m,boolean b){} public android.util.Size[] getOutputSizes(int n){return null;} public boolean isOutputSupportedFor(int n){return false;}',
 'params.StreamConfiguration':'public StreamConfiguration(int a,int b,int c,boolean d){}',
 'params.StreamConfigurationDuration':'','params.HighSpeedVideoConfiguration':'','params.ReprocessFormatsMap':'',
 'impl.CameraMetadataNative':'','CaptureRequest':'public static class Builder { public Builder(android.hardware.camera2.impl.CameraMetadataNative m,boolean r,int s,String i,java.util.Set<String> ids){} }'}
 files=[]
 for name,body in definitions.items():
  pkg,cls=(p+name).rsplit('.',1)
  src=stubs/(cls+'.java');stubs.mkdir(exist_ok=True)
  src.write_text('package '+pkg+'; public class '+cls+'{'+body+'}',encoding='ascii')
  files.append(src)
 src=root/'camera/legacy/CameraConstructCompat.java'
 sp.run(['javac','--release','11','-g:none','-cp',sdk,'-d',work,*files,src],check=True)
 cls=work/'com/xiaomi/compat/camera2/CameraConstructCompat.class'
 sp.run(['java','-cp',tools/'d8.jar','com.android.tools.r8.D8','--release','--min-api','34','--output',work,cls],check=True)
 path=work/'psyche-camera-compat.jar'
 with zipfile.ZipFile(path,'x') as z:
  i=zipfile.ZipInfo('classes.dex')
  i.create_system=0
  i.extra=struct.pack('<HH3s',0xcafe,3,bytes(3))
  z.writestr(i,(work/'classes.dex').read_bytes())
 h=hashlib.sha256(path.read_bytes()).hexdigest()
 print(path.name,h)
 if h!='36aae321be308bf8c8211239602220ef0fc83e310b8f6fe73ba456c7cccb7794':raise ValueError('incompatible output')

if __name__=='__main__':build(*sys.argv[1:])
