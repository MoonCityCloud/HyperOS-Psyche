# 输入清单 / Input manifest

按相对路径准备文件，所有摘要均为 SHA-256。原版签名只在复现原包时需要。

Supply these files locally. All hashes use SHA-256. Only reference/ is optional for independent signing.

## BSP

| Relative path | SHA-256 |
| --- | --- |
| `hardware/boot.img` | `98112d9aabe724c4dec7ca6c2c2c320af56054060c5e65a06f8aa941852f5822` |
| `hardware/dtbo.img` | `a58d4e780448ef6a7aade704d4e27b993e8e7d9863175ef4002d614a7c15b1e9` |
| `hardware/vendor_boot.img` | `9fc1ba4fedbd14b6e210b697836e8e32eb841f25c87b71b19ed9ccff3804c276` |
| `hardware/odm.img` | `3f7ba97714b74d77169f36eba91ce527a930ea260917068f2722e43701877fe4` |
| `hardware/vendor.img` | `49b78f1ecc032168ed4e4b8590817ef71f6f62d65a5424f8f69b2bdb0c927e2d` |
| `reference/vbmeta.img` | `8523e06f6597ac027075bfb63fc18b3ca6a2e31787a9f57a173bc05981b20a56` |
| `reference/vbmeta_system.img` | `4ccacef5670e56f0f846b3e2f4c8621e1ddd9f7799cde8df4414e9cafb58b561` |
| `files/product/app/Biometric/Biometric.apk` | `be2aa1ed0e7dad8f7e8d8de7a8ff0d752225885c5db16f2e8226cd0d8aedd511` |
| `files/product/app/LyraSdkSpp/LyraSdkSpp.apk` | `c6026c69ee2809c7e05205833a63abdc52a9eec7ea5056cb4efb434e36ebb3fc` |
| `files/product/etc/device_features/psyche.xml` | `cb637546c68a9b025a54b2e92eaeed4cf91fce9f074d7176b3eb0c12fc8db43b` |
| `files/product/etc/permissions/ims_ext_common.xml` | `6996639edb36cb0f8053056a3509859d4435321320e749b6800a8f6d434398f4` |
| `files/product/overlay/AospFrameworkResOverlay.apk` | `2e961271b483ec1c0f0d782f19e94a06aeb889ecb884e567d8ef9ec16dc413a6` |
| `files/product/overlay/DevicesAndroidOverlay.apk` | `da16a98c6d3c82359d54778a18f1cfa1c494422a6ae02ad7599d8097fb3d7aed` |
| `files/product/overlay/DevicesOverlay.apk` | `3a53f93c56ec1f38bdaed29b405b4c7437587a540ccd528749a6a756e81ae477` |
| `files/product/overlay/PsycheDeviceInfo.apk` | `d8629cacb3b55e195936fb5dff5a7a8552c3001155dde7815b7ba0439ab6498e` |
| `files/system_ext/etc/permissions/com.qualcomm.location.xml` | `22547e6558a31238b6b19cdcf05edb7fb2a99fbe5d986b3ed4eccb51024c3ede` |
| `files/system_ext/etc/permissions/privapp-permissions-com.qualcomm.location.xml` | `49f6ee491dddd97fe5199afb7ff1158149bb9c4905810050b38a1c9cd8a89311` |
| `files/system_ext/etc/selinux/system_ext_property_contexts` | `5e60d69ddb902e0da228abf8f5b2a216bad930a99d7f1031fb1858a57eeb54d2` |
| `files/system_ext/lib/libminksocket_system.so` | `1043606f5b1b9744cf10ed6786bab4fd2b6e2f99de08088a5f5b5071aeb8456f` |
| `files/system_ext/lib/libmmparser_lite.so` | `ba9c07c740779f09a50b3fe0946eff10a81225ce448821e266c3d47e8b04d15a` |
| `files/system_ext/lib64/libminksocket_system.so` | `eca2f99c9cc0aba3581b7253e2cb06e8a3a9a3f4f0846647f03f55cf5dffc617` |
| `files/system_ext/priv-app/com.qualcomm.location12X/com.qualcomm.location.apk` | `afc1bf8a1fc500ae1c5bbcc60487856c831009e0f0a4f1307511cde1dc130d4a` |
| `files/system_ext/priv-app/ims12x/ims.apk` | `56f103215b1aa301e65b6ecde29bb67318cba07f3f3d91d2196372fd14d44172` |
| `files/system_ext/priv-app/ims12x/lib/arm64/libimscamera_jni.so` | `ca4d474673554aec9422472a2e53bdd68ee38cdb47d2670a946c8f394b271590` |
| `files/system_ext/priv-app/ims12x/lib/arm64/libimsmedia_jni.so` | `7c7fb6a42b73871d4772b1e0e507bdcd2afc8b3d5679c9324619c56d6b425492` |
| `files/mi_ext/product/etc/cust_features/device_features.xml` | `e72560a3ecf6ec377dea0adf016a0128b751432750a49e60fbad589c02e3915b` |

## Kit

| Relative path | SHA-256 |
| --- | --- |
| `images/bluetooth.img` | `d2230942dbac2c3d2a2b26e427311ee3aa1654de562c6998219f064b22614c9e` |
| `images/dsp.img` | `ad87cad498de7992803941869fa0db29afc9f824946dea351694a66618979ae7` |
| `images/modem.img` | `81253d7971d52c5ac032152c8bb62eb5ea3485035a3974ae98b54f3ccd018db1` |
| `images/imagefv.img` | `1388c6c751a7527b2bc52acbc9ef17d42b8794da969516e43c6966da249188a9` |
| `images/qupfw.img` | `bf00b04a665882376b8feeae0af762fa181f4311964be4bbfd9f5208095bee66` |
| `images/aop.img` | `940a1f34693cb4bf96c95f45eb59c50963515a50d1504ac24cd708092c653b4d` |
| `images/devcfg.img` | `08424726082aff681cea56df87e4d8b910b3de63aded9e9b674e6ce93fbd9993` |
| `images/cmnlib.img` | `905a5d189609a6890b101211e7dc3f9a8f11fb3455041db161a0a04fc08bb32a` |
| `images/cmnlib64.img` | `0c938ea61342770594eeff2e5382da3cdae0d568625f9100eb878171cc762aa3` |
| `images/featenabler.img` | `df797c493f9dd9636933693db1acaea9951cff0552febb95a3e7c24ebbc3ce85` |
| `images/hyp.img` | `7a14cd20fb9ddbcd08d999db026f0d940bdc283611082119b4e57f8987047e18` |
| `images/keymaster.img` | `9125c0d8f382964fcd2b927c40c02b032eeac7b1b121064840d2bd9297d60a49` |
| `images/uefisecapp.img` | `2ba415a5e7f71eb673101ad0ae57294de585018300b53f518ae01507412ec853` |
| `images/tz.img` | `b366c8c08ea8a11ea4247e387a92f1d58c37087acfcd70e1f9cea88bd5c665cf` |
| `images/abl.img` | `e6a4d2715c47274143845f661f49488613a59d8d12b135061dfd72ef4551e156` |
| `images/xbl_config.img` | `66401110579e12b2e561d494f49db897e46924dff635d40e199b654394f4d534` |
| `images/xbl.img` | `f31e8286bfbe2aa625767840cb45a5934e161d0916358f32be20e125d04d9cd7` |
| `super.header` | `bb7c1cf2dd1b930a0b9d4187922cdb5f4067f2f65ef7c502870c7dd463c826f9` |
| `platform-tools/fastboot.exe` | `04a4105ecbd9407e1dd65d6e7301b62ae96fdbd64ece3ce8cddb8059193abbeb` |
| `platform-tools/AdbWinApi.dll` | `9a56e72fe1372cb722a80c00b79dcecf2b37165884e470ed05f00c668c0043b0` |
| `platform-tools/AdbWinUsbApi.dll` | `5e77ccb2f25cd3a97553745adf1cd28a5fe8137cf64613b7fef9c6f92ff91f37` |
| `platform-tools/libwinpthread-1.dll` | `055f5a8693720186e21bfd35f68aead1510f1a7d104f8cd8485c0ed6bcb42a94` |
| `platform-tools/NOTICE.txt` | `b319ee2dc88f5d38b0921b0349bf6f7a1f7b30453ecef2180a74989503d7f704` |
| `platform-tools/source.properties` | `382f8b27c4af692501671a83e725217629c45883cfedeb29a1a3fd8e5b191677` |

`super.header` is the first 1,048,576 bytes of the raw ENG52 super image. The Windows files use Android Platform-Tools 36.0.0.

仅适用于本项目的国行 A 槽布局。固件文件名省略 `_a`，目标分区仍由 [parts.h](../packaging/parts.h) 指定。
