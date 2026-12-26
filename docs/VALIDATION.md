# 构建验证 / Build validation

## ENG52 FULL

本次验证全部在电脑离线完成。用 `tools/donor.py` 从 11,775,225,968 字节的原始 OTA 提取四个供体镜像。设备文件与固件从单独持有的 ENG52 FULL 导出。用 `pipeline.py --reference` 重新编译并构建，未从参考包复制四个成品上层镜像。最终 ZIP 和原包逐字节一致。

The tested reference build used the original venice OTA and board inputs exported from ENG52 FULL. It regenerated the four upper images, rebuilt both camera libraries, verified two rebuilt native components against vendor, compiled the installer, regenerated the layout, checked the AVB chain and read back every image from the output ZIP. The SHA-256 of the entire archive matched the reference.

| 项目 / Item | 结果 / Result |
| --- | --- |
| OTA, 4 partitions | All four source hashes matched [donor.json](../configs/donor.json) |
| 4 rebuilt EROFS images with AVB footers | All four matched [kit.json](../configs/kit.json) |
| Boot v3 | Repacked using the existing compiled ENG43 kernel and matching header and ramdisk. SHA-256 matched `boot.img` |
| `psyche68.jar` | `ff31d6fd2ac71f81fe5f7cd57a80efa78d76624eb065ca80eba31af9984a78b1` |
| `psyche-camera-compat.jar` | `36aae321be308bf8c8211239602220ef0fc83e310b8f6fe73ba456c7cccb7794` |
| `psyche-touch` | `81b233080b090de48b89752f5137a1185ed074703d86e695727319fd2db7422e` |
| `libmiphone_preview_ldc.so` | `be11afd13312f18ac6c947ecb3659de9836d94725948398b68f85738945aa198` |
| ARM64 `update-binary` | `b38d457b74685a79cfe5f539e4c5140642f91f084e43801891d93a65b405128a` |
| Reference AVB digest | `a6aa82e179c2181b4b2a2c3eb9dad753deb8b0ab8e6555509a130a2c2e50dc6d` |
| ZIP64 | 37 entries, 23 images, 10,090,103,823 bytes |
| Archive SHA-256 | `e5dff4ebb50229dcde5b860dfbbeba1a5a4ae0d0cb4e19074d1259faebb9b056` |

## 自签包验证 / Independent signing test

从公开仓库重新克隆 [fb11cd7](https://github.com/MoonCityCloud/HyperOS-Psyche/commit/fb11cd7874ec869a84b0f0033dac9bea1a143f0b)，用单独准备的依赖、原始供体分区和本地 12X 材料运行 `pipeline.py --key`，工程编号为 `ENG1052`。测试使用一次性 RSA-4096 密钥，结束后已删除。此编号只用于离线验证，没有发布对应刷机包。

We tested a fresh public clone of the linked commit with separately staged tools, the donor partitions and local device inputs. The pipeline built an offline `ENG1052` candidate with a temporary RSA-4096 key. The key was removed. These digests describe that particular test run. Using your own key changes the output.

| 检查 / Check | 结果 / Result |
| --- | --- |
| ZIP64 | 37 entries, 10,090,100,556 bytes |
| SHA-256 | `1dd2a6dc6ea4093632f9873c3a50765959c57324956d3b7086972c6d522ca175` |
| AVB digest | `a4261cfb6d7ba5d3e988d1b48e7d94753023fd89d5d2e99bb69b6d765df71577` |
| Image readback | 23/23 hashes matched the candidate manifest. All 23 names, offsets and sizes matched ENG52. |
| Changed image hashes | Only `vbmeta_system_a` and `vbmeta_a`. The other 21 images, including `super`, matched ENG52. |
| Installer metadata | Both installer tags, partition tables, notes and platform-tool hashes checked. The two AVB images and their chain were verified separately with avbtool. |

使用 [README](../README.md#build) 的自签示例后，可在原始说明文件仍可用时重复以下检查。命令只读取本地文件。说明文件的输入可以使用 LF 或 CRLF，ZIP 中统一为带有 UTF-8 BOM 的 CRLF。首次临时检查只转换了比较一侧的换行符，造成误报。按 ZIP 实际要求重新逐字节比对通过，单元测试已覆盖两种换行输入。

After the custom build in the README, keep the original notes and run the following check. It verifies the archive and the fixed image layout. The pipeline verifies signatures separately. The notes check expects a UTF-8 BOM and CRLF in the ZIP, including when the source uses LF.

```powershell
& $py verify_custom.py "$W\custom\full" ENG1052 $env:PSYCHE_NOTES
```

**验证范围 / Scope**  本次没有操作手机，未验证自签包实机升级、全量固件刷写、数据清除或回锁。五个硬件镜像沿用既有版本，内核和 Recovery 未从头编译。These checks did not access a phone. No flash, wipe, relock or data-preserving upgrade was performed. The build retains five hardware images. The kernel and recovery were not rebuilt from scratch during this verification.

## 独立组件 / Components

下列 PowerShell 命令沿用 [README](../README.md#build) 的变量，输出目录须为新目录。单独构建不需要连接手机。

These commands reuse the README variables and expect new output directories. The default pipeline already runs the first four steps.

```powershell
& $py framework.py camera-apk "$W\donor" "$W\camera.apk"
& $py tools/camera.py "$W\camera.apk" $tools "$W\camera68"
& $py tools/legacy.py $tools "$W\legacy"
& $py native.py "$W\bsp\hardware\vendor.img" "$W\donor\system.img" $clang "$W\native"
& $py boot.py split "$W\bsp\hardware\boot.img" "$W\bootparts"
& $py boot.py build "$W\bootparts" "$W\bootparts\Image" "$tools\avbtool.py" "$W\boot-rebuilt.img"
```

- `tools/camera.py` uses D8, dexlib2, local interface stubs and an unmodified signed camera APK. Intermediate DEX files can contain vendor code. Keep the work directory private. For a manual `framework.py build`, place `psyche-camera-compat.jar` beside `psyche68.jar` before calling the tool.
- `native.py` derives a temporary waveform header from the installed AW8697 firmware and links against the donor's binder library. Its preview shim requests a fallback when the optional DSP path cannot run. File offsets are valid only after checking the entire vendor image.
- `tools/codecs.py INPUT.xml OUTPUT.xml` replays the two HEVC ranking and throughput changes against the pinned pre-ENG45 XML. It verifies the resulting ENG46 hash. This is a component test, not a vendor image editor.
- `tools/settings.py Settings.apk ENG38_overlay.apk OUTPUT.apk` updates resource references in the original device-info overlay. The output is unsigned. Use the approved signed device file for an exact reference build. Changing an overlay or its signer requires a new compatibility and hash profile.
- `port52.py plan OLD PORT NEW OUTPUT.json` compares four mounted Linux directory trees, including ownership, modes and extended attributes. Review conflicts using the [migration guide](PORTING.zh-CN.md).

## Linux 内核 / Linux kernel

在全新的 Linux 源码目录操作，先按上游准备 LLVM、Clang、DTC 和其余构建环境。以下 `--build` 会修改该检出目录。验证阶段从上游固定提交取得所有受影响文件并执行了补丁预检。完整源码编译结果取决于构建环境。

Use a fresh Linux checkout with the upstream build prerequisites. The default command checks the source hashes and runs `git apply --check`. The optional build command modifies the checkout. The patch preflight was tested against files from the pinned revision. Use [kernel.json](../configs/kernel.json) to check the final config, module symbol versions and Image. Compiler versions and build metadata can affect reproducibility.

```bash
git clone https://github.com/hanliu660-gif/android_kernel_xiaomi_psyche.git ../kernel-psyche
git -C ../kernel-psyche checkout --detach 3d76c57d6d335e9c13b1efcba6882f262c2017ab
python3 tools/kernel.py ../kernel-psyche
python3 tools/kernel.py ../kernel-psyche --build --jobs 4
```

`camera35.patch` targets `psyche/external/ext-camera`. The WWAN and UFS patches target the kernel root. The reference release string is `6.18.32-android17-5-gb1e96f99cc54-psyche`. Only an exact matching Image can be substituted in the boot command. Replacing drivers, vendor_boot or a kernel ABI needs a separate board bring-up and a new verified profile.

## 故障定位 / Troubleshooting

| 错误 / Error | 检查 / Check |
| --- | --- |
| `unrecognized avbtool` | Verify the file itself against [toolchain.json](../configs/toolchain.json). An HTML download or CRLF conversion changes the hash. |
| `content mismatch` | Inspect the named file in the donor, [upper.json](../configs/upper.json) and external file manifest. Keep APK signatures and hashes intact. |
| `untrusted key` | Verify the public AVB binary's SHA-256, independent of PEM text and X.509 certificate hashes. Check both root and chained identities. |
| `reference ZIP differs` | Compare `layout.json`, `images.json`, installer hash, platform-tools, zlib, timestamps and line endings. Discard incomplete `.partial` files. |
| Output already exists | Choose a new directory. Never reuse a failed build as input. |

本工程没有自动发布素材或刷机的功能。提交问题时只附构建版本、失败阶段、返回码和相关摘要，避免上传设备标识、私钥、原始镜像、照片或完整日志。
