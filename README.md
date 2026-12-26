# HyperOS-Psyche

**小米 12X 国行 · Xiaomi 12X CN · `psyche` · 2112123AC · Slot A**

`OS4.0.100.1.XLDCNXM Beta` · ENG52 FULL · Android 17 / SDK 37 · Linux 6.18.32 · Skyward 0.6.1

[中文](#zh) · [English](#en) · [构建 / Build](#build) · [输入 / Inputs](docs/INPUTS.md) · [移植指南](docs/PORTING.zh-CN.md) · [验证 / Validation](docs/VALIDATION.md)

<a id="zh"></a>

## 中文

这是小米 12X 的非官方 HyperOS 4 移植工程。维护者和 AI 可以在自己的电脑上从小米 18 国行 `venice` 全量 OTA 重建四个上层分区，编译相机、震动和安装器代码，验证 AVB，再生成 Skyward 卡刷与 Windows Fastboot 线刷共用的 ZIP64 文件。

**构建还需要本地设备材料。** 仓库公开项目的适配代码、参数、补丁和测试。小米系统、驱动、签名应用、原版 ROM、密钥和用户数据均不随仓库分发。仅克隆仓库或仅持有两款手机的官方 ROM，无法重建这个版本。需要另备 [12X 材料清单](docs/INPUTS.md) 中的文件，或从有权使用的 ENG52 FULL 中一次性导出。后续执行 `pipeline.py` 无需访问原 ZIP、作者的电脑或手机。

### 这个版本改了什么

| 部分 | 实现 |
| --- | --- |
| 系统 | 复用供体 EROFS 的未修改文件和元数据，按 [分区配方](configs/upper.json) 重新分配修改块，处理预装推广和 OTA 组件，迁移录屏，恢复 12X 参数、显示密度、动画、模糊及触感属性。 |
| 相机 | 保留小米原签名相机 6.8.003520.2。按固定 APK 构建机型配置、广角、画幅、水印底图、旋转、机型和 2× 参数预览兼容层。历史 Camera2 兼容库独立编译。 |
| 硬件 | 复用已验证的 12X 启动与硬件镜像、指纹和 IMS 等设备组件。重新编译 AW8697 震动服务和预览畸变校正兼容库，与 vendor 中的实际字节比对。动态防抖和 DSP 校正仍有兼容性取舍。 |
| 内核与 Recovery | 提供固定上游提交、相机、WWAN 和 UFS 补丁。Skyward 12X 源码在[独立仓库](https://github.com/MoonCityCloud/Skyward-Xiaomi-12X/tree/16f3076451658dfbef080a182b8132872ae4b592)，本流程保留配套 vendor_boot。 |
| 安装包 | 重建 AVB 哈希树、逻辑分区布局和 ZIP64 偏移表，编译 ARM64 安装器。顺序为 17 个底包固件、5 个启动相关镜像、最后 super。线刷和卡刷保留各自的数据处理流程，详见[随包说明](packaging/README.txt)。 |

### 使用边界

- 下方命令只在电脑上读写构建目录。没有连接手机的步骤，也不会运行刷机脚本。
- FULL 会写入 XBL、ABL、TZ、Keymaster、基带等关键固件。只针对匹配的国行、已解锁、当前 A 槽环境。中断、错误固件或防回滚限制可能导致设备无法启动。不要锁回引导器，先独立备份。保留数据选项也无法保证数据安全。
- 离线复现通过并不代表在每台设备上刷写安全。新密钥版本需要独立验证信任链和升级路径。切换供体前先读 [AI 移植指南](docs/PORTING.zh-CN.md)，不要通过删除哈希检查来接受不匹配的素材。

<a id="en"></a>

## English

HyperOS-Psyche is an unofficial Xiaomi 12X port. It rebuilds four Android framework images from the full Chinese Xiaomi 18 `venice` OTA. It compiles the camera compatibility libraries, haptics service, preview shim and ARM64 installer, checks Android Verified Boot and emits a single ZIP64 package for Skyward Recovery and Windows Fastboot.

**Local device inputs are required.** The repository contains porting code, configuration, patches and tests. It does not distribute the operating system, firmware, OEM applications, proprietary libraries, user data or private keys. A checkout and the two stock ROMs alone are insufficient. Supply the [board and kit inputs](docs/INPUTS.md) independently or export them once from an authorized ENG52 FULL package. The build then runs offline without the original ZIP, the maintainer's workstation or a phone.

- **Framework** — Reuse the donor's unchanged EROFS contents. Apply the [file layout](configs/upper.json) and [property overrides](configs/properties.json) for device identity, display, haptics, the screen recorder, IMS, preloads and OTA components.
- **Camera and hardware** — Keep Xiaomi's signed camera 6.8.003520.2 intact. Build the 12X profile, lens selection and watermark compatibility layer, plus the separate legacy Camera2 library. Rebuild and compare the AW8697 service and preview fallback against vendor. This build does not claim full factory EIS or DSP correction.
- **Kernel and Recovery** — Pin the Linux 6.18.32 source and provide camera, WWAN and UFS patches. Use the matching vendor_boot from the [Skyward 12X project](https://github.com/MoonCityCloud/Skyward-Xiaomi-12X/tree/16f3076451658dfbef080a182b8132872ae4b592). The default pipeline preserves the five approved hardware images.
- **Installation** — The archive contains 17 firmware images, five boot-related images and super last. The [installer notes](packaging/README.txt) cover data choices. All build commands below operate offline on host files after prerequisites are staged.

**Risk** — FULL writes boot-critical firmware including XBL, ABL, TZ, Keymaster and modem. Use only on matching unlocked Chinese hardware with slot A active. Back up independently. An interruption or rollback mismatch can prevent boot. Do not relock the bootloader. A matching ZIP hash does not establish that flashing, wiping or changing keys is safe on a particular device.

<a id="build"></a>

## 构建 / Build

### 1. 环境 / Environment

测试环境为 Windows x64、Python 3.13.7、JDK 27.0.1.0.3、NDK r29。准备 Git、OpenSSL、Python 3.11+、支持 `--release 11` 和 `--release 17` 的 JDK，以及支持大文件的文件系统。建议预留约 80 GB 空间。使用独立空输出目录，不要加 `python -O`。以下示例在仓库根目录的 PowerShell 执行。请按需调整输入文件和 SDK 路径。

The reference host used Windows x64, Python 3.13.7, JDK 27.0.1.0.3 and NDK r29. Use Git, OpenSSL on PATH, Python 3.11+, a JDK supporting both Java targets, and a large-file filesystem. Allow about 80 GB of workspace. Use fresh output directories and leave Python assertions enabled. Run these commands in PowerShell from the repository root. Adjust local paths to match your installation.

```powershell
git clone https://github.com/MoonCityCloud/HyperOS-Psyche.git
Set-Location HyperOS-Psyche
python -m venv .venv
$py = (Resolve-Path .venv\Scripts\python.exe).Path
& $py -m pip install -r requirements.txt
& $py -m unittest discover -s tests -v
$W = Join-Path (Get-Location) 'work'
$SDK = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
$clang = Join-Path $SDK 'ndk\29.0.14206865\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe'
$tools = Join-Path $W 'tools'
& $py tools/prepare.py $tools --sdk $SDK --fetch-missing
```

通过 SDK Manager 准备 `platforms;android-36`、`build-tools;35.0.0`、NDK r29。`--fetch-missing` 只允许用 curl 获取 Maven 依赖和 AOSP avbtool。离线环境可按 [版本锁](configs/toolchain.json) 手动准备 8 个文件，然后执行 `tools/prepare.py $tools`。该脚本逐项验证 SHA-256。

Install Android SDK Platform 36 revision 2, Build-Tools 35.0.0 and NDK r29 via SDK Manager. To use local SDK archives, replace `--sdk $SDK` with `--downloads <folder>` containing `platform-36_r02.zip` and `build-tools_r35_windows.zip`. The optional fetch flag uses curl for three Maven artifacts and AOSP avbtool. For fully offline use, put all eight [locked tools](configs/toolchain.json) in the tools directory and omit the flags. The SDK platform is a compiler input. The target OS uses SDK 37.

### 2. 供体和设备材料 / Donor and board inputs

```powershell
$D0 = Join-Path $W 'venice-ota_full-OS4.0.100.1.XEQCNXM-user-17.0-c454092396.zip'
& $py tools/donor.py $D0 "$W\donor"
& $py inputs.py
```

`tools/donor.py` checks the entire [OTA](configs/donor.json), operation hashes, extents and partition digests. It produces `product.img`, `system.img`, `system_ext.img` and `mi_ext.img`. 供体不提供 12X 引导固件。不要用小米 18 的同名硬件分区替代。

**已有设备材料时跳过下面三条导出命令。** 按[清单](docs/INPUTS.md)放好 `$W\bsp` 和 `$W\kit`。没有单独材料但有合法取得的 R0 时，按以下方法一次性生成。R0 的完整哈希见第 3 步。

**Skip the three export commands if you already have the board and kit directories.** Otherwise, use an authorized local reference archive to extract five board images, 19 device files, two reference vbmeta images, 17 firmware images, the LP header and six Windows platform-tool files. The reference signatures are unnecessary for your own signing route.

```powershell
$R0 = Join-Path $W 'Xiaomi-12X_psyche_OS4.0.100.1.XLDCNXM_Beta_ENG52_FULL_CN_A.zip'
& $py port52.py split $R0 "$W\base"
& $py framework.py export-board "$W\base" "$W\bsp"
& $py build.py export-kit $R0 "$W\kit"
& $py build.py verify-kit "$W\kit"
```

### 3. 复现原包 / Reference build

```powershell
& $py pipeline.py "$W\donor" "$W\bsp" "$W\kit" $tools $clang "$W\ref" --reference
Get-Content "$W\ref\full\SHA256.txt"
```

`--reference` 重新编译和重建后使用已签名的原版 vbmeta，校验全部 23 个镜像、AVB 链及最终 ZIP。结果必须与下列值一致。原私钥不参与此流程。

Reference mode rebuilds the framework, checks the original signed vbmeta pair against the resulting images, then verifies all 23 stored images and the complete archive. It never needs the original private key.

```text
ref/full/psyche_CN_A_ENG52_FULL_CANDIDATE.zip
10090103823 bytes
SHA-256 e5dff4ebb50229dcde5b860dfbbeba1a5a4ae0d0cb4e19074d1259faebb9b056
```

### 4. 自有签名 / Independent signing

另选一个工程编号。自备离线 RSA-4096 PEM，保存在仓库外。先按 `packaging/README.txt` 编写准确的随包说明，包含工程编号、完整系统版本、密钥变化、风险和已验证范围。不要直接沿用原包身份。

Choose a distinct engineering tag. Keep your own RSA-4096 PEM outside the repository. Prepare UTF-8 notes that include the new tag, `OS4.0.100.1.XLDCNXM Beta`, key change, tests and risks. The example expects these two environment variables to point at your files.

```powershell
& $py pipeline.py "$W\donor" "$W\bsp" "$W\kit" $tools $clang "$W\custom" --key $env:PSYCHE_AVB_KEY --tag ENG1052 --notes $env:PSYCHE_NOTES
if ($LASTEXITCODE -ne 0) { throw 'Custom build failed' }
& $py verify_custom.py "$W\custom\full" ENG1052 $env:PSYCHE_NOTES
```

`sign.py` creates fresh vbmeta_system and vbmeta with SHA256_RSA4096, verifies the chained public key and reports its digest. A new signing identity changes the package. This profile uses rollback indices 0 and 1685577600. Do not lower a device's existing rollback floor. 自签版仅生成候选包，保数据升级和实机刷入需要另行确认。

### 5. 源码与后续移植 / Development

- [移植方法 / Porting guide](docs/PORTING.zh-CN.md) — 给维护者和 AI 的三方比较流程。For a future donor, compare old stock, the port and new stock before changing the pinned inputs.
- [内核、组件与测试 / Kernel, components and verification](docs/VALIDATION.md) — 单独构建与检查方式、已验证项目和限制。Includes component commands, validated outputs and limits.
- [输入表 / Input manifest](docs/INPUTS.md) — 每个外部文件的路径和摘要。Generated by `inputs.py`.

## 署名和许可 / Credits and licensing

12X 适配 / Device port — **Selenopolis Nephele** · **Codex Astra**

Skyward 原作者 / Original author — [Kirk Lin](https://github.com/kirklin/skyward)

内核上游 / Kernel upstream — [hanliu660-gif/android_kernel_xiaomi_psyche](https://github.com/hanliu660-gif/android_kernel_xiaomi_psyche/tree/3d76c57d6d335e9c13b1efcba6882f262c2017ab)

原创构建工具、适配代码和文档采用 [Apache-2.0](LICENSE)。`packaging/` 沿用 [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt)，内核补丁采用 [GPL-2.0-only](LICENSES/GPL-2.0-only.txt)。外部厂商文件和构建工具遵循其各自条款。

Original tools, port code and documentation use Apache-2.0. Installer files under `packaging/` retain AGPL-3.0-or-later. Kernel patches use GPL-2.0-only. See [NOTICE](NOTICE) for scope and upstream attribution. No OEM material or signing rights are granted by this repository.
