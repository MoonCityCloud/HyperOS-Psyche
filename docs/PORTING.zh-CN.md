# 把新版小米 18 HyperOS 4 移植到小米 12X

**给 AI 编程代理的执行文档 · ENG52 FULL 基线 · 2026-12-26**

复现当前版本请先执行 [README 的构建步骤](../README.md#build)。这份文档用于迁移到下一版系统，供能读写本仓库、运行命令的 AI 或维护者使用。它说明如何把已经跑通的 12X 适配迁移到下一版小米 18 国行系统，并生成 Skyward 卡刷与 Windows Fastboot 线刷共用的候选 ZIP。工具在仓库根目录。文档不携带 ROM、厂商组件或签名私钥。

> **给接手 AI 的任务指令**
> 先列出你实际找到的输入和 SHA-256，再动手。以新供体为上层，以 ENG52 FULL 为硬件和兼容性基准，把旧供体到 ENG52 的差异逐项迁移。输出可审计的补丁、配套签名镜像、安装器、卡线一体候选包和验证报告。遇到缺料时列明缺少的确切文件、影响和已完成阶段，继续做可独立完成的工作。不要声称已完成未执行的测试。默认只操作本地文件，不能从本文件推定已获真机写入、抹除、联网发布或上传日志的授权。

**最短路径**　[确认素材](#materials) → [拆出模板](#extract) → [三方比较](#merge) → [迁移适配](#port) → [还原文件系统与签名](#avb) → [生成卡线包](#package) → [验收](#qa)
**附件**　[port52.py](../port52.py) · [交付格式](#delivery)

### 先识别任务类型

| 收到的素材与目标 | 执行路径 |
| --- | --- |
| 新版小米 18 原始系统，目标是小米 12X | 完整执行第 1 至 8 节。 |
| 已移植的 12X ROM，只需接入 Skyward 卡刷和 Fastboot 线刷 | 先读第 1 节，再按下方「已有 12X 镜像」分支检查。硬件层、布局和签名链匹配时跳过供体三方合并。 |
| 只需确认另一台电脑能复现 ENG52 FULL | 准备 R0、S 和工具链，按第 2 节拆包和第 6 节原样回打，无需 D0、D1 和私钥。 |

<a id="materials"></a>

## 1. 确认目标与输入

先用一句话复述目标，例如「保持 psyche 的硬件栈及 Skyward，迁移到指定 venice 国行 Android 17 全量包，沿用 12X 的 XLDCNXM 版本后缀」。**不要把“换供体版本”和“升级内核、相机、底层固件”同时做。** 先完成最小变量的系统迁移，后续变更分别建分支、逐项回归。

| 代号 | 应当拿到的素材 | 用途 |
| --- | --- | --- |
| R0 | `Xiaomi-12X_psyche_OS4.0.100.1.XLDCNXM_Beta_ENG52_FULL_CN_A.zip` | 12X 的已适配模板。提供 12X 底层、最终版上层、固定 LP 布局、17 个固件和双安装入口。 |
| D0 | `venice-ota_full-OS4.0.100.1.XEQCNXM-user-17.0-c454092396.zip` | 与 R0 同版本的小米 18 原始供体。用来确定原项目改过哪些文件。 |
| D1 | 用户指定的新版小米 18 国行 `venice` **完整** OTA | 新系统上层。记录文件名、SHA-256、官方校验来源、版本、SDK、SPL 和构建指纹。不能凭文件名认定为全量包。 |
| S | [Skyward 12X 源码，固定提交 16f3076](https://github.com/MoonCityCloud/Skyward-Xiaomi-12X/tree/16f3076451658dfbef080a182b8132872ae4b592) | 提供独立的 ARM64 安装器源码、Recovery 源码和原包校验器。公开仓库里没有移植 ROM 和厂商文件。 |
| K | 自有可信 AVB 签名环境及其已知公钥，必要时另有自有 RRO 签名环境 | 只向工具传入受控路径或签名服务。不要索取、展示、提交或打包私钥。原厂应用保持原签名。 |

```text
R0   10090103823 bytes  e5dff4ebb50229dcde5b860dfbbeba1a5a4ae0d0cb4e19074d1259faebb9b056
D0   11775225968 bytes  b6d808172720b2895e454b329dc6c6320245178e54ec074b1764b31b51dcdef7
D0 payload.bin          d54c1b25b1fbcad9812e5f104d77fa7ffa7efa6590fb94f6366522e371cdf99c
R0 成品 vbmeta digest   a6aa82e179c2181b4b2a2c3eb9dad753deb8b0ab8e6555509a130a2c2e50dc6d
R0 AVB 公钥二进制 SHA256 81f0e665ccbdbc9eeb52f83f375250828fc3f897da0931fa7665d29ce0df9c57
```

**不要拿错基线。** 实机调试版 ENG52 的摘要以 `fc79d64f` 开头，曾用应用更新方式运行 6.8 相机。发布时把原签名 APK 固化进 `product`，重建了 `vbmeta_system`，得到上面的成品摘要。调试差分、手机相机工程归档、旧 ENG38、普通 ENG52 及 GitHub 的源码 ZIP 均不能直接替代 R0。

### 缺料或目标变化时怎么处理

- **只有 R0**　执行拆分、AVB 检查和无变更回打，建立可复现实验。缺新供体时不得改个版本号当成移植。
- **有 R0、D1，缺 D0**　可盘点 R0 与 D1，按第 4 节建立手工候选清单。两者的差异混合了机型改动和上游升级，不能自动全量覆盖。先找同版 D0 或可信的旧版逐文件清单。
- **没有 R0**　可分析供体，但脚本不能生成此 FULL 变体。需要等效的 12X 已验证分区、LP 元数据、固件与打包模板，并重新审计偏移、目标、固件基线和安装器。不要拿小米 18 或小米 12 的底层填空。
- **没有原项目私钥**　仍可完成提取、三方分析、系统改造和原包回打。新建独立签名链必须有维护者授权，并单独验证设备接受条件和升级兼容性。不能保证沿用原签名或保数据升级。
- **换 SoC、非国行、B 槽、改 LP 几何、跨 Android 大版本或更换内核**　先重新建立板级支持与启动验证。本文的自动封包器限定国行 12X `2112123AC`、`psyche`、已解锁、A 槽、Android 17 / SDK 37、Boot v3、6.18.32 及同一组硬件镜像。

<a id="extract"></a>

## 2. 建立可复现的工作区

建议把耗时的文件系统构建放在隔离 Linux 环境，使用能保留 Linux UID、GID、符号链接、硬链接、capabilities 和 SELinux 标签的文件系统。Windows 可负责离线拆分、签名检查、NDK 编译和线刷脚本测试。先按实际输入、四套镜像、展开目录和临时 ZIP 计算空间。对大文件用流式处理。原始素材设为只读，每个构建使用新目录。

```text
work/
  input/                 R0、D0、D1，原件只读
  skyward/               固定版本源码
  port52.py              仓库根目录提供
  packaging/             当前仓库的安装器源码与参考脚本
  base/                  拆出的 11 个参考镜像 + base.json
  d0/  d1/               两个供体的原始逻辑镜像
  mount/{old,port,new}/  每套下各有 mi_ext、product、system、system_ext 四个只读根
  stage/                 新上层的可写副本，和 mount/new 同目录结构
  signed/                最终 11 个镜像，目录内不放密钥
  reports/               输入清单、三方计划、补丁决策、校验、模拟测试
  candidate/             封包器创建，开始前应不存在
```

准备 Python 3.11+、Git、可信 AOSP `avbtool.py`、OpenSSL、能读 Android 全量 payload 的工具、erofs-utils、e2fsprogs、liblp 工具、AAPT2、apksigner、VINTF / SELinux 检查工具和 NDK r29。先保存版本和 `--help`。如果复用已验证的硬件层，**不需要为每次 ROM 更新重编内核或 Recovery**。

以下示例用 POSIX Shell。先在 `work` 内定义 `R0`、`D0`、`D1`、`AVB`、`CLANG` 的实际路径。`CLANG` 指向 NDK 的 clang 可执行文件。所有命令均用于电脑端。

```sh
set -eu
mkdir -p reports
git clone https://github.com/MoonCityCloud/Skyward-Xiaomi-12X.git skyward
git -C skyward checkout --detach 16f3076451658dfbef080a182b8132872ae4b592
sha256sum "$R0" "$D0" "$D1" > reports/inputs.sha256
python3 port52.py split "$R0" base
python3 "$AVB" verify_image --image base/vbmeta.img --follow_chain_partitions
python3 "$AVB" calculate_vbmeta_digest --image base/vbmeta.img --hash_algorithm sha256
```

逐字比对摘要。`split` 仅接受指定 R0，从原始 ZIP64 读取五个启动镜像，并从共享 `super` 中按该版已核对的线性范围拆出六个逻辑镜像。它不直接释放可执行的刷写脚本。对其他包要通过 `lpdump` / `lpunpack` 重新解析所有 extent，不要套用本表。

| R0 逻辑分区 | 相对 raw super 起点的字节偏移 | 分区字节数，含 AVB 空间 | 文件系统与新版本来源 |
| --- | ---: | ---: | --- |
| mi_ext | 1048576 | 181817344 | EROFS，D1 合并机型功能配置 |
| odm | 183500800 | 35651584 | ext4，原样保留 R0 |
| product | 219152384 | 5027811328 | EROFS，D1 合并应用、功能表和 RRO |
| system | 5247074304 | 977866752 | EROFS，D1 保留同版 Framework |
| system_ext | 6225395712 | 816181248 | EROFS，D1 合并 IMS、定位和相机兼容层 |
| vendor | 7042236416 | 1658847232 | ext4，原样保留 R0 |

`super.img` 总长 **9,126,805,504 字节**。`boot`、`dtbo`、`vendor_boot`、`vendor`、`odm` 这五项组成本文固定的硬件层。先检查 `base/base.json`，保留参考文件不变。`vbmeta` 与 `vbmeta_system` 由最终镜像及授权签名环境决定。

### 已有 12X 镜像，只转换安装方式

这条分支需要匹配的 R0 和原作者允许使用的目标 12X ROM。此处的「目标」是待重新打包的 12X 系统。它可以来自解压的 Fastboot 包、卡刷包或完整 payload。

1. 解包前检查成员名、覆盖、符号链接和目标大小。不要运行来源包的脚本。若有 `super.img`，识别 raw 或 sparse；只在确认是 Android sparse 时运行 `simg2img super.img super.raw.img`。对 raw 文件用 `lpdump` 检查槽位和分组，用 `lpunpack` 按 LP 元数据提取逻辑分区。多段 sparse 先按该版本工具说明确认顺序。若来自 payload，按 manifest 直接恢复完整分区。
2. 只在识别到已验证的 A 槽实体后，把镜像整理到新的 `signed/`。文件名为 `boot.img`、`dtbo.img`、`vendor_boot.img`、`vbmeta.img`、`vbmeta_system.img`、`mi_ext.img`、`odm.img`、`product.img`、`system.img`、`system_ext.img`、`vendor.img`。不能只按名字去掉 `_a` 或把空 B 槽当作系统镜像。
3. 对比两套包的 LP 分区名、只读标志、组容量、快照状态、文件系统和有效长度。目标必须能装入 R0 的六个逻辑范围，且最终签名镜像长度与表中一致。对照 `base/base.json` 核实五个硬件镜像完全相同。若不一致，不能只把原包的 `vendor_boot` 换成 Skyward 再沿用旧签名。
4. 用维护者独立提供的公钥核对目标的两级 AVB 和所有分区描述符，确认设备、系统版本、安全补丁与防回滚条件。若 11 项镜像完整且均通过，保持其内容不变，从第 6 节生成新安装器和新包。该路径可以不接触私钥。若必须改镜像，回到第 4、5 节重建，不能用旧 vbmeta 冒充新系统的签名。
5. 若目标是不同底层、其他内核或只包含一组差分，先还原准确的源版本并重新验证。未经审计的其他 12X ROM 不可通过删除脚本里的硬件锁来接入本模板。

### 提取两个供体

1. 检查 OTA 内 `META-INF/com/android/metadata`、`payload_properties.txt` 和 payload manifest。要求 `pre-device=venice`、SDK 37、目标版本匹配。校验官方来源及 payload 的长度、哈希和可用签名。发现依赖旧分区的增量操作时，先取得对应完整源，不能把差分文件当镜像。
2. 对 D0、D1 各提取 `system,system_ext,product,mi_ext`。例如所装 `payload-dumper-go` 支持 `-p` 和 `-o` 时执行下列命令。若该版本只接受 payload 文件，则先流式提取各自的 `payload.bin`。核对输出与各自 manifest 的 `new_partition_info` 长度和 SHA-256。
3. 对每个输出读文件系统魔数和 AVB 描述符。遇到 Android sparse，先检查格式与逻辑长度，再用 `simg2img` 得到 raw 工作副本。拒绝把 sparse 字节流直接当作 EROFS 或写入 `super`。

```sh
payload-dumper-go -p system,system_ext,product,mi_ext -o d0 "$D0"
payload-dumper-go -p system,system_ext,product,mi_ext -o d1 "$D1"
```

下列是本项目 D0 的提取结果，供排查错误版本或解包方式。新 D1 应使用自己的 manifest。

```text
mi_ext      9b31739a9395fa451b3a6d2ec03667a9cb09675fabf126f8552aa2d34e0ad41c
product     f0bc2aa3c60abb781cc73a268dfaf7c596cb70eca65430a3e82074e055aeff0e
system      67f83dfaff3d8257f9fa0df0c3406383138b5de03bb01c3043ac54058a6cb6b9
system_ext  ba7f2d6cd6bf76fca5ef9db75377c3592b40d5b6b197e1df16757e11871a40be
```

<a id="merge"></a>

## 3. 先找出 12X 改动，再移到新供体

在隔离 Linux 构建环境中把 12 份上层文件系统分别挂载为只读、禁止执行。示例假设镜像为已确认的 raw EROFS，且当前目录是 `work`。使用支持 EROFS 的虚拟机；若使用提取器，必须同时导出 UID、GID、mode、SELinux 标签、capabilities、符号链接和硬链接关系。普通 NTFS 文件副本无法代表这些属性。

```sh
for pair in old:d0 port:base new:d1; do
  root=mount/${pair%:*}
  for p in mi_ext product system system_ext; do
    mkdir -p "$root/$p"
    mount -t erofs -o loop,ro,nodev,nosuid,noexec "${pair#*:}/$p.img" "$root/$p"
    findmnt -no SOURCE,FSTYPE,OPTIONS "$root/$p"
  done
done
python3 port52.py plan mount/old mount/port mount/new reports/plan.json
mkdir stage
rsync -aHAX --numeric-ids mount/new/ stage/
```

挂载与保留属性需要相应的 Linux 权限。`plan` 只读目录，不跟随符号链接。每项记录 `[st_mode,uid,gid,xattr十六进制表,文件摘要或链接目标]`。目录项没有内容摘要。另建硬链接清单并检查链接数，因为脚本不比较 inode 拓扑、时间戳或分区镜像元数据。若挂载层看不到实际标签，先修复提取流程。

| D0、R0、D1 的关系 | 新工作树中的动作 |
| --- | --- |
| R0 = D0 或 R0 = D1 | 保留 D1，工具省略这类路径。包括 D1 新增文件，仍须单独检查新增推广、OTA 和硬件入口。 |
| R0 ≠ D0 且 D1 = D0 | 得到 `add`、`remove` 或 `modify` 候选。按下一节的用途与依赖裁决，不能盲目全量回放。 |
| 新旧双方都改了同一路径且结果不同 | 标为 `conflict`。文本文件按属性键、XML 节点、服务名或策略类型合并。APK、JAR、ELF、RRO 应成组匹配 ABI、证书和资源，不能二进制拼接。 |
| 一方删除，另一方更新，或两边新增同名文件 | 按冲突处理。先判断上游是否已移除接口、改名或把实现移到 APEX。 |

### 实际执行合并的规则

1. 从 D1 的完整工作树开始，**不从 R0 整树开始覆盖新版文件**。保存 `reports/decisions.jsonl`。每条至少包含路径、D0/R0/D1 摘要、动作、依据、依赖、期望检查和结果摘要。处理全部冲突后再构建。
2. 对 `copy-port`，先确认源和目的都在预期分区根下，父路径不是符号链接。按组件根复制，不跟随链接，保留元数据。已在 R0 和 D1 同时存在的目录先做子树差异审核，避免整目录覆盖 D1 的新成员。
3. 对 `merge`，从 D1 开始生成最小补丁，要求每个目标键、服务或资源准确命中预期次数。写回后再次解析。找不到节点时先查新版实现，不能用旧字节偏移补丁。
4. 对 `remove`，只处理依赖已核实的工作副本。保留删除清单和源摘要。只删除确实失配的预编译产物，检查对应 APK/JAR 是否含可供 ART 重建的 dex。遇到无 dex 的预优化组件时先恢复配套构建产物。
5. 对 `keep-new` 和 `defer` 分别记录理由。影响启动、解密、电话、设置、AVB 的未决项阻止交付。可选功能暂不支持时保留明确限制，不能靠隐藏报错充当修复。

<a id="port"></a>

### 一条合并决策怎样落到文件

以相机为例。D0 和 D1 都有 `product/priv-app/MiuiCamera`，R0 在另一个目录提供同包名 APK。单独处理“删除旧目录”和“添加新目录”可能留下两个相机。应以包名 `com.android.camera` 为单位合并。

1. 用 `aapt2 dump badging` 与 `apksigner verify --print-certs` 检查三个根中的 APK。列出所有能注册该包名的路径和签名摘要，包括附带 split APK 的目录。
2. 在 `stage` 以外建立本次构建专用的隔离目录。核实路径和包名后，仅把工作副本中的冲突目录移入隔离区。不得改动 `mount` 或原始镜像。将 R0 的 `MiuiCam12X` 整个目录复制到工作树，保留目录元数据。
3. 把第 4.3 节的两个 JAR 与权限 XML 当成同一次变更。对于 D1 已有的 XML，按 library 名合并所需项，保留 D1 的其余声明。任何同名不同实现都进入冲突清单。
4. 重扫四个上层分区，要求同包名只有一套有效 base APK、所有声明的库路径均存在、无遗留旧版 oat，并与第 4.3 节的应用和适配库摘要匹配。将全部结果作为一项决策入账，任一检查失败就回滚整个组件组。

## 4. 按子系统迁移

下列均是**分区镜像内部的相对路径**。例如 `system/system/build.prop` 表示 `system.img` 内的 `system/build.prop`。先核实 D1 的布局。

### 4.1 版本、机型和画面

- 比较 `system/system/build.prop` 及 `{product,system_ext,mi_ext}/etc/build.prop`。解析键值、定位属性实际归属，合并后去重。维持 D1 的 Framework、SDK、构建标识和真实补丁级别。机型字段按 R0 对应分区恢复 `psyche`、Xiaomi 12X、实际屏幕参数；不能把 vendor 安全补丁日期提升到供体日期。
- 从正式版本名提取数字段，例如 `OS4.0.100.1.XEQCNXM` → `OS4.0.100.1.XLDCNXM`。本版 `ro.build.version.incremental` 使用无空格的版本，显示用的 `ro.mi.os.version.incremental`、`ro.build.display.id` 在对应的原有定义后保留 ` Beta`。不要把 OTA 内部构建流水号当作可见版本，也不要全局替换所有出现的 `venice`。
- 把 `product/etc/device_features/psyche.xml`、`mi_ext/product/etc/cust_features/device_features.xml` 作为硬件能力参考，移出供体 `venice.xml`。按 D1 节点结构重做开关。参考密度 440、`defaultFps=120`、`fpsList=[120,90,60]`，与面板实际模式及省电策略交叉核对。保留软件模糊、完整动效，去掉 AI 实体键等不存在的硬件入口。按 12X 光学屏下指纹校验，不能把超声波参数带过来。
- 对 `product/overlay/{DevicesOverlay,DevicesAndroidOverlay,AospFrameworkResOverlay,PsycheDeviceInfo}.apk`，用 `aapt2 dump resources` 和 `aapt2 dump xmltree` 分析新目标包与覆盖包。核对目标包、overlayable、资源类型、圆角、挖孔、状态栏、超级岛和指纹中心。特别比较新版 Settings 的 `res/layout/miui_all_specs.xml`。资源 ID 变化时，针对新资源表重新编译自有覆盖包，保留目标控件、ID、类型和层级，再追加适配者信息。不能复用旧版数字 ID。验证「全部参数与信息」真实打开。
- 保留 `product/app/Biometric` 及其依赖，检查 `product/app/LyraSdkSpp/LyraSdkSpp.apk` 和陈旧 oat。保留小米原有查找设备、账号和激活流程。遇到存储安全提示时核对 Keymaster、FBE、权限和日志，不屏蔽安全告警。

### 4.2 上层应用、服务与通话

| 功能 | 从 R0 提取的适配依据 | 验收方法 |
| --- | --- | --- |
| 双卡、IMS、VoLTE | 对照 `system_ext/priv-app/ims12x/ims.apk` 和同目录 `lib/arm64` 的 `libSurfaceUtil_jni.so`、`libimscamera_jni.so`、`libimsmedia_jni.so`，以及 `product/etc/permissions/ims_ext_common.xml`。避免再注册供体 `priv-app/ims` 的同包名副本。 | 检查 APK 证书、特权权限、JNI 依赖及双路语音能力。信号格、IMS 注册、实际通话分开记录。 |
| 高通定位 | 逐组核对 `system_ext/priv-app/com.qualcomm.location12X`、`etc/permissions/com.qualcomm.location.xml`、`etc/permissions/privapp-permissions-com.qualcomm.location.xml`。 | 查服务是否持续工作、权限是否完整。取得定位授权后才做室外测试，不保存坐标。 |
| 原生库 | 核对 `system_ext/lib/libminksocket_system.so`、`lib64/libminksocket_system.so` 和 `lib/libmmparser_lite.so`。 | 比对 ELF 位数、SONAME、DT_NEEDED 和 linker namespace。优先使用满足 ABI 的新库。 |
| 录屏 | ENG39 把原签名 `product/data-app/MIUIScreenRecorder` 移至 `product/app/MIUIScreenRecorder`，同步校正 `product/etc/removable_apk_info.xml`。 | 排除重复包名，确认确为系统应用。实测录屏、保存、相册播放和拖动定位。 |
| 启动服务 | 对照 `system_ext/etc/init/init.launch_boost.rc`。当前内核缺少 `/dev/iorap_dev`，不要让 `iorapd` 在此情况下反复启动。 | 检查启动条件与后来触发的 `start`，观察进程重启计数，保留其他启动服务。 |

**去推广和 OTA**　先用应用包名、签名、依赖及角色识别。R0 的候选路径包括 `product/app/{MSA,AnalyticsCore,ThirdAppAssistant,XiaoaiRecommendation,GooglePrintRecommendationService}`、`product/priv-app/{MiGameCenterSDKService,MiniGameService}` 及 `product/data-app` 下的游戏中心、商城、阅读器、第三方输入法等。按清单逐项处理，保证保留有效输入法、桌面、权限控制器、电话、首次设置、账号和迁移依赖。D1 新增的推广项要单独盘点。项目没有适用的官方增量升级链，R0 去掉了 `product/app/Updater`、`product/etc/pipeline_infos/com.android.updater`、`system_ext/bin/miupdater` 和 `system_ext/etc/init/miupdater.rc`。不要因此删除系统的快照、回滚或加密服务。

### 4.3 相机必须按版本成组处理

优先锁定 ENG52 已适配的原厂版本，先验证 ROM。D1 的新相机单独立项。以下 4 组路径取自最终 ZIP，必须一起检查。

| 路径 | 要做的事 |
| --- | --- |
| `product/priv-app/MiuiCam12X/MiuiCam12X.apk` | 保持 `com.android.camera`、原名称、小米签名和 `6.8.003520.2` 版本。移除冲突的 `product/priv-app/MiuiCamera` 实例。 |
| `system_ext/framework/psyche68.jar` | 保留同版 12X 设备配置、JPEG 和水印兼容逻辑。 |
| `system_ext/etc/permissions/miui-cameraopt.xml` | 合并 `psyche.camera68` 库声明与所需依赖，检验实际类加载顺序，不能覆盖新系统的其他库声明。 |
| `product/framework/psyche-camera-compat.jar` 与 `product/etc/permissions/psyche-camera-compat.xml` | 作为历史兼容组核对；不要对全部应用注入 6.8 类，也不要把同名类重复打进启动类路径。 |

```text
MiuiCam12X.apk  e1f4c6a49190e97955c73178419c88aa2abcd88fbaf33c8b12587e6214736d43
psyche68.jar    ff31d6fd2ac71f81fe5f7cd57a80efa78d76624eb065ca80eba31af9984a78b1
```

若新版相机不可避免，先枚举新版 dex 的设备配置接口、类名、参数与返回类型，再对照 12X 的 Camera2 能力和物理镜头映射。不要把 6.8 混淆类名硬套到不同 APK。保留签名并单独构建兼容层；无法满足时回退到上表的整套组合。重点验证以下历史故障。

- **0.6×** 要以实际视场和活跃物理镜头验证，不能只看按钮。2× 是主摄裁切，不能虚构长焦。
- **水印** 以同一拍摄请求的时间戳或帧号关联 JPEG 与 `TotalCaptureResult`。保留原始 JPEG 和 EXIF，合成仅读取有效缓冲区，旋转只应用一次。检查底图亮度、机型、快门、ISO、方向和 2× 预览及成片参数。元数据缺失时不能编造数值。
- **视频** 比较陀螺仪和重力数据的时间基准、OIS/EIS 状态及几乎静止时的帧间位移。预览、原文件的离线解码和相册显示分别判定。仅见防抖标志不能证明已恢复原厂防抖。

### 4.4 保持板级接口一致

本路径原样使用 R0 的 `boot`、`dtbo`、`vendor_boot`、`vendor`、`odm`。记录以下原因，后续升级时逐项复核。

- 6.18.32 内核基于 [psyche 上游 3d76c57](https://github.com/hanliu660-gif/android_kernel_xiaomi_psyche/tree/3d76c57d6d335e9c13b1efcba6882f262c2017ab)，另有相机、WWAN 和 12X 专用 UFS 改动。ENG43 为排查待机黑屏，针对 `xiaomi,psyche` 停用 UFS 动态调频和随调频切换 WriteBooster 的路径。这是针对已观察到的 I/O 停滞的处理，长期稳定性需要复测。
- 不要单换 Image。若另开内核分支，同步早期 ramdisk 和 `vendor/lib/modules` 的模块、依赖、加载顺序，检查 vermagic、符号和固件。复核 `modules.load.618_modem` 里 `mhi_sat` 在 `mhi_pci_generic` 前启动。
- ENG45/46 在 vendor 媒体配置中把非安全 HEVC 解码器 `c2.qti.hevc.decoder` 与 `.low_latency` 排序改为 2048/2049，调整 `c2.android.hevc.decoder` 在 `!slow-cpu` 下的 blocks-per-second 上限到 3645000。目的是减少部分录屏回放紫斑。保留安全解码路径，测试 1080×2400 与 4K，不要禁用所有硬解。
- 12X 无独立 `recovery`、`init_boot` 分区。Skyward 0.6.1 的主程序、`psyche-km-compat`、`skyward/device.toml` 在 `vendor_boot` 中。保留原有 QCA6390 供电时序、`ath11k`、vendor supplicant 和 Keymaster 4.0 兼容链。变更 Recovery 时应匹配 ramdisk、DTB、AVB，并另建硬件基线。不能刷入测试 RAM 镜像。

<a id="avb"></a>

## 5. 重建 EROFS 与 AVB

### 5.1 先过启动兼容性检查

- 以 R0 的 `vendor`、`odm` 为设备侧，以合并后的 `system`、`system_ext`、`product` 为框架侧。汇总实际 VINTF manifest、兼容矩阵、FCM 级别、AIDL/HIDL 实例与内核配置。用当前 Android 分支配套的 `checkvintf --check-compat` 和 `--dirmap` 指向各自的实际根。若 `system.img` 内含 `system/`，映射 `/system` 到该子目录。缺少内核配置、SKU 或 APEX 输入时记录为检查不完整，不能当作通过。
- 从 `vendor/etc/selinux/plat_sepolicy_vers.txt` 和实际文件确定 mapping 版本。ENG52 原路径使用 `202604` 映射、policy 31。组合平台、system_ext、product 的 CIL、对应 mapping、genfs、vendor 的 `plat_pub_versioned.cil`、vendor 和 odm 策略。用匹配的 `secilc` 编译，检查 `system_ext/etc/selinux/system_ext_property_contexts` 是否存在重复或失配声明。不可通过 permissive、跳过 neverallow 或移除整套校验来交付。
- 以每个组件的 package name、版本、证书、shared UID、uses-library、权限名单和 dex 依赖为键查重。用 `readelf -d` 检查启动关键库的动态依赖。新框架引用的必需 HAL 若无法由 12X 提供，先处理兼容接口或选择兼容供体。

### 5.2 重建四个上层分区

**这里选择重新生成文件系统**，避免把 ENG52 的 inode 编号、空闲块、DEX 偏移和资源 ID 写进新版本。历史工程做过定点修改，那些地址只对当时的特定镜像有效。

1. 对每个分区导出 D1 与 R0 的 `fs_config`、文件上下文、压缩格式、块大小和原始 AVB 信息。沿用 D1 的通用对象属性，对新增 12X 路径使用 R0 记录；移动文件时按新路径重新核验上下文。单独检查 SELinux xattr、文件 capabilities、硬链接与符号链接。没有可信标签时暂停构建该分区。
2. 在 `signed` 放入五个未经改动的硬件镜像。`system`、`mi_ext`、`system_ext`、`product` 由四套 `stage` 重建。先用 `add_hashtree_footer --calc_max_image_size` 求出文件系统上限。不要把表中的整个分区长度交给文件系统占满。
3. 示例使用 Android 版 `mkfs.erofs` 和已保留元数据的 Linux 文件树。确认本机参数与目标内核支持的压缩格式。若目录元数据不完整，应改用 Android 构建工具载入核实过的 `fs_config` 和 `file_contexts`，随后重新挂载逐项核对。禁止把未经核验的桌面端解包结果直接打回去。

```sh
mkdir signed
for p in boot dtbo vendor_boot vendor odm; do
  cp "base/$p.img" "signed/$p.img"
done

# 示例以 product 为例。四项都要独立设置并检查。
p=product
size=5027811328
max=$(python3 "$AVB" add_hashtree_footer --partition_size "$size" \
  --hash_algorithm sha256 --do_not_generate_fec --calc_max_image_size)
mkfs.erofs -b 4096 -zlz4hc,9 "signed/$p.img" "stage/$p"
test "$(stat -c %s "signed/$p.img")" -le "$max"
fsck.erofs "signed/$p.img"
python3 "$AVB" info_image --image "base/$p.img" > "reports/$p.reference-avb.txt"
```

4. 从参考信息确认分区名、hash 算法、FEC 模式、salt 与属性集合。对四个上层分区按 D1 的实际构建信息给出 `FP`（本次 psyche 分区指纹）、`SPL`（真实补丁日期）与 `SALT`（本分区 32 字节十六进制 salt）。不能复制别的分区的根摘要。若新增 AVB 属性或发生元数据变化，逐条合并并保存审核结果。R0 上层的三个属性示例如下。

```sh
: "${FP:?需要实际分区指纹}" "${SPL:?需要真实补丁日期}" "${SALT:?需要分区 salt}"
python3 "$AVB" add_hashtree_footer --image "signed/$p.img" \
  --partition_name "$p" --partition_size "$size" --hash_algorithm sha256 \
  --salt "$SALT" --do_not_generate_fec \
  --prop "com.android.build.$p.fingerprint:$FP" \
  --prop "com.android.build.$p.os_version:17" \
  --prop "com.android.build.$p.security_patch:$SPL"
test "$(stat -c %s "signed/$p.img")" -eq "$size"
python3 "$AVB" info_image --image "signed/$p.img" > "reports/$p.final-avb.txt"
```

5. 重新只读挂载四个生成镜像，比对 `stage` 的路径集合、每个文件内容、链接关系、权限和标签。`fsck.erofs` 通过不能替代这个步骤。若超限，先统计增量最大的目录和无用预编译产物，调整内核支持的压缩方式。仍然放不下时停止固定布局方案，不能截断或挪用其他分区。

### 5.3 构建配套签名链

R0 使用 `SHA256_RSA4096`、`flags=0`，两个 vbmeta 均填充到 131072 字节。`vbmeta_system` 包含四个上层的 hashtree 描述符；根 `vbmeta` 包含三个启动镜像的 hash、两个底层逻辑分区的 hashtree，以及指向 `vbmeta_system` 的链描述符。链的 rollback index location 为 **1**，区别于子镜像文件头里的 location。参考根索引为 0、子索引为 1685577600，**这些值不能用来推断另一台设备允许的最低索引**。

以下示例仅适用于维护者提供的、与此布局兼容的同一签名身份。`KEY` 由受控签名环境提供；两个回滚索引须经过维护者和当前基线核实，不能降低。若采用签名服务，换成相应的授权调用。不得在报告或材料里写入真实私钥。

```sh
: "${KEY:?授权签名环境}" "${SYSTEM_RB:?子索引}" "${ROOT_RB:?根索引}"
python3 "$AVB" extract_public_key --key "$KEY" --output reports/system.avbpubkey
python3 "$AVB" make_vbmeta_image --algorithm SHA256_RSA4096 --key "$KEY" \
  --flags 0 --rollback_index "$SYSTEM_RB" --padding_size 131072 \
  --include_descriptors_from_image signed/mi_ext.img \
  --include_descriptors_from_image signed/product.img \
  --include_descriptors_from_image signed/system.img \
  --include_descriptors_from_image signed/system_ext.img \
  --output signed/vbmeta_system.img
python3 "$AVB" make_vbmeta_image --algorithm SHA256_RSA4096 --key "$KEY" \
  --flags 0 --rollback_index "$ROOT_RB" --padding_size 131072 \
  --chain_partition vbmeta_system:1:reports/system.avbpubkey \
  --include_descriptors_from_image signed/boot.img \
  --include_descriptors_from_image signed/dtbo.img \
  --include_descriptors_from_image signed/vendor_boot.img \
  --include_descriptors_from_image signed/odm.img \
  --include_descriptors_from_image signed/vendor.img \
  --output signed/vbmeta.img
python3 "$AVB" verify_image --image signed/vbmeta_system.img --key "$KEY"
python3 "$AVB" verify_image --image signed/vbmeta.img --key "$KEY" \
  --expected_chain_partition vbmeta_system:1:reports/system.avbpubkey
python3 "$AVB" calculate_vbmeta_digest --image signed/vbmeta.img --hash_algorithm sha256
sha256sum reports/system.avbpubkey
```

独立核对授权公钥摘要。不能把待验证镜像中读到的公钥自动当作信任来源。若原始启动镜像没有可导入的 footer，需从已验证 R0 的根描述符保留不变的硬件项，并用维护者签名工具重建，不得生成缺项的 vbmeta。改动仅涉及上层且证书未变时，根 vbmeta 可能保持不变，仍要验证整条链。

<a id="package"></a>

## 6. 生成卡刷、线刷共用的候选包

**本工具只生成与当前 FULL 布局相同的封闭测试候选包。** 不做设备探测和写入。它也不提供不含底层固件的普通版生成器。仅需系统日常更新时，应另行维护只写六个镜像的安装器；不能简单把 17 个镜像从本包删除。

### 先做一次无改动回打

`CLANG` 指向 NDK r29 中的 clang。取原包自带说明作为无修改测试的输入。下方示例中的 `REFKEY` 是已知 R0 的公开摘要，仅适用于这条原始签名链。

```sh
CFILE=packaging/install.c
REFKEY=81f0e665ccbdbc9eeb52f83f375250828fc3f897da0931fa7665d29ce0df9c57
python3 -c 'import sys,zipfile;sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read("README.txt"))' "$R0" > reports/README.ref.txt
python3 port52.py bundle "$R0" base roundtrip "$AVB" "$REFKEY" "$CFILE" "$CLANG" \
  ENG52 "OS4.0.100.1.XLDCNXM Beta" reports/README.ref.txt
cat roundtrip/SHA256.txt
```

本次用 Windows x64、Python 3.13.7 和 NDK r29 运行了拆分与无改动回打。重新编译的安装器 SHA-256 为 `b38d457b74685a79cfe5f539e4c5140642f91f084e43801891d93a65b405128a`，整包大小与 SHA-256 均匹配 R0。跨平台的 NDK、换行或 zlib 差异可能导致整包不同。若原样回打失败，应先逐项核对镜像、安装器、ZIP64 本地头和压缩器，不要删掉断言伪造成功。

### 再构建真正的新版本

在 `reports/README.new.txt` 写清版本、国行 A 槽限制、固件基线、清除方式、回退风险和测试状态。内容中必须包含实际 `TAG` 和 `VERSION`。`TRUSTED_PUB_SHA256` 必须来自预先核实的维护者公钥。`TAG` 使用新的工程编号，例如 `ENG53`。`VERSION` 按第 4 节用 D1 实际版本生成，不要直接复制示例。`candidate` 应为不存在的目录。

```sh
: "${TAG:?新工程编号}" "${VERSION:?新系统显示版本}" "${TRUSTED_PUB_SHA256:?公钥摘要}"
python3 port52.py bundle "$R0" signed candidate "$AVB" "$TRUSTED_PUB_SHA256" \
  "$CFILE" "$CLANG" "$TAG" "$VERSION" reports/README.new.txt
cat candidate/SHA256.txt
```

封包器不读取镜像内部的系统属性。另行检查实际 `build.prop`、Android metadata、安装器提示、文件名与发布说明一致。`ENG52` 保留给原包回打，不能给新 ROM 使用。

### 为什么不能把 ZIP 解压后替换文件再压回去

1. 模板里的 17 个 A 槽固件来自已核对的 12X 参考包。依次是 `bluetooth、dsp、modem、imagefv、qupfw、aop、devcfg、cmnlib、cmnlib64、featenabler、hyp、keymaster、uefisecapp、tz、abl、xbl_config、xbl`。它们只来自固定哈希的 R0，不能从 D1 提取。之后是 `dtbo_a、vendor_boot_a、boot_a、vbmeta_system_a、vbmeta_a`，最后写共享的 `super`。
2. 脚本从原始 super 复制首个 1 MiB 的 LP 元数据，确认各间隙为零，按表填入六个已验证分区。镜像用 ZIP64、`ZIP_STORED`、无数据描述符，记录每一项**实际数据起始位置**、长度和 SHA-256。偏移不等于 ZIP 目录记录的 header offset。
3. 使用新表生成 `parts.h` 并重编 `META-INF/com/google/android/update-binary`。同一份表写入 Windows 的 `install.ps1` 和 `SHA256SUMS.txt`，保留原平台工具及许可。脚本从成品重读 23 个条目，确认布局、长度、CRC、摘要及安装文件。失败留下 `build.partial`，不得分发。
4. [原仓库校验器](https://github.com/MoonCityCloud/Skyward-Xiaomi-12X/blob/16f3076451658dfbef080a182b8132872ae4b592/tools/eng52-full/installer.py) 固定了 ENG52 原始包、原布局和 ELF 的哈希。它应拒绝新包。新版本用自己的独立清单与重读结果验收，不能去掉旧校验器的保护。

<a id="qa"></a>

## 7. 先验收候选包，再安排真机验证

### 7.1 必做的离线检查

- 用独立实现解析候选 ZIP 的本地文件头及 ZIP64 目录，拒绝重复路径、目录穿越、重叠范围及越界读写。对照 `layout.json`、`parts.h` 和 PowerShell 内的 `$layout`。从成品再次拆出 super，用 liblp 验证元数据副本、槽位、分组、长度、对齐和六个逻辑镜像的哈希，再次验证 AVB。不要用只接受旧 R0 的 `split` 读取新候选。
- 在断开手机的 Windows 测试环境完整解压，运行 `verify.cmd` 预期得到 `PASS`。测试线刷分支时使用隔离的 Fastboot 替身和小样本，绝不把测试替身或调试密钥放入成品。
- 对安装器做隔离 ARM64 测试。模拟错误设备、B 槽、锁定、低电量、未完成快照、分区被占用、源镜像损坏、固件基线不符、超时、反向确认、写入中断、回读不一致和已有恢复请求。真实执行路径不得对宿主物理磁盘开放。验证任何写前失败都无写入，任何写入失败都不会触发随后清除。
- Skyward 安装器音量上保留、音量下清除，两次同向短按，中间松开。反向或单次超时 90 秒取消。卡刷必须在 23 项同步和回读全部通过后，才可向空闲的 `misc` 登记下一次启动的恢复出厂请求。线刷只在 23 个写入命令成功并明确选择清除时依次擦除 `userdata` 和 `metadata`。保留分支不得调用擦除命令。线刷没有卡刷的全分区回读能力。
- 本项目历史模拟记录有 289 个 ARM64 回归用例和 20 种 Windows 模拟情形。**这些数字不是新候选的测试成绩。** 新包报告要列出实际执行的命令、样本、结果及未覆盖项。

### 7.2 获得对应授权后才进入实机阶段

默认停在离线候选。先确认独立备份、恢复路径、设备型号、解锁状态、当前 A 槽、无快照合并、电量至少 60% 和原有固件基线。即使保留数据，FULL 仍会重写引导固件。写入中断可能使设备无法进入 Fastboot。禁止靠回锁、改槽或格式化处理未知故障。

先在匹配的环境验证上层和配套 vbmeta，避免把完整引导固件重写当作每次调试的第一步。只读采样结果按以下顺序判读。

| 阶段或故障 | 先验证什么 | 修复后怎样判定 |
| --- | --- | --- |
| 卡第一屏、循环重启 | 从 Recovery 保留可用的 `/sys/fs/pstore`，区分内核、first-stage mount、AVB、VINTF 和 SELinux 的首个错误。 | 正常挂载，策略 Enforcing，关键 HAL 和 Zygote 稳定。 |
| 首次设置回退、桌面崩溃 | 看最早的异常栈和缺失组件，核对 OOBE、系统迁移服务、权限与 Settings 资源。 | 用户可按正常流程进行设置、选择系统提供的跳过选项并进入桌面，不绕过账号或激活验证。 |
| ADB 在线但黑屏、电源键无响应 | 比较多次 `/proc/diskstats`、阻塞任务、F2FS checkpoint、UFS 状态及可用的内核日志。 | 待机唤醒、重启和持续 I/O 正常。ADB 可返回简单命令不足以证明存储正常。 |
| 有信号但无法拨号 | 分开看两路 radio power、SIM、语音服务、IMS capabilities 和未完成请求。 | 两张 SIM 分别完成正常拨入、拨出和双向音频。不能自行拨号，不使用紧急号码。 |
| 高刷、指纹或锁屏亮度异常 | 观察亮屏滑动时实际显示模式、RRO、屏幕几何和光学指纹高亮状态。 | 60/90/120 Hz 切换符合策略。用户在设备上登记和解锁，未触指纹时不应持续异常变暗。 |
| 相机和录屏 | 依次测试 1×↔0.6×、2×、3:4↔9:16、三类水印、前后摄、录像和电影模式退出。另查录屏回放。 | 对比底图、预览和成片，验证方向、参数、保存、稳定性、回放，不能只验证服务进程存活。 |
| Recovery 和保数据 | 核对 Skyward 触摸、WLAN、挂载及用户本人输入锁屏凭据后的解密结果。用专建的无隐私测试文件校验升级前后哈希。 | Android 启动完成且槽位成功、文件级加密正常、预期 AVB 摘要一致。清除测试须另有明确授权且与保数据测试分开。 |

若已经开始刷写后失败，保持当前 Recovery 或 Bootloader 会话，记录最后成功分区和第一条错误。先确认可恢复性，再决定下一步。不能把选择 B 槽当作可靠回退，因为两槽共享 `super`。禁止触碰 GPT、FRP、persist、modemst、fsg、设备身份和校准分区。

<a id="delivery"></a>

## 8. 交付给维护者的内容

每完成一阶段，更新 `reports/status.md`。每项写「已通过」「失败」「未测」或「因缺料阻塞」，并附证据路径。最终请按下面的格式回答，不能只说构建成功。

```text
版本与机型    D1 的真实版本 → 12X 目标版本 / 工程编号 / 目标槽位
材料          R0、D0、D1 和源码提交，签名公钥摘要，工具链版本
改动          按分区列出复制、合并、移除、保留、待处理及理由
镜像          11 项镜像、23 项外层写入表、AVB 摘要与 ZIP SHA-256
测试          离线 / 模拟 / 真机分列，写明失败和未测项
交付位置      候选 ZIP、README、补丁、构建脚本、日志摘要和还原方案
限制          当前能否用于测试、还缺哪些证据，禁止用于哪些目标
```

保留 [Kirk Lin 的 Skyward 原始署名](https://github.com/kirklin/skyward/tree/99785c206255ca791ecbda7babbb6be8f42b0d2b)。12X 适配署名为 **Selenopolis Nephele** 与 **Codex Astra**，在「全部参数与信息」中显示，避免在「关于」重复。Recovery 与安装器源码遵循[项目许可](https://github.com/MoonCityCloud/Skyward-Xiaomi-12X/blob/16f3076451658dfbef080a182b8132872ae4b592/LICENSE)，内核及厂商文件分别遵循各自的许可。公开说明不等于可以公开分发 ROM、应用、工具链或密钥。
