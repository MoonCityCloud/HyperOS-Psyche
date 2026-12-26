[CmdletBinding()]
param([switch]$Install)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$layout = ConvertFrom-Json -InputObject @'
[
 [
  "bluetooth_a",
  70,
  1048576,
  "d2230942dbac2c3d2a2b26e427311ee3aa1654de562c6998219f064b22614c9e"
 ],
 [
  "dsp_a",
  1048710,
  67108864,
  "ad87cad498de7992803941869fa0db29afc9f824946dea351694a66618979ae7"
 ],
 [
  "modem_a",
  68157640,
  469762048,
  "81253d7971d52c5ac032152c8bb62eb5ea3485035a3974ae98b54f3ccd018db1"
 ],
 [
  "imagefv_a",
  537919756,
  50331648,
  "1388c6c751a7527b2bc52acbc9ef17d42b8794da969516e43c6966da249188a9"
 ],
 [
  "qupfw_a",
  588251470,
  131072,
  "bf00b04a665882376b8feeae0af762fa181f4311964be4bbfd9f5208095bee66"
 ],
 [
  "aop_a",
  588382606,
  524288,
  "940a1f34693cb4bf96c95f45eb59c50963515a50d1504ac24cd708092c653b4d"
 ],
 [
  "devcfg_a",
  588906961,
  262144,
  "08424726082aff681cea56df87e4d8b910b3de63aded9e9b674e6ce93fbd9993"
 ],
 [
  "cmnlib_a",
  589169172,
  1048576,
  "905a5d189609a6890b101211e7dc3f9a8f11fb3455041db161a0a04fc08bb32a"
 ],
 [
  "cmnlib64_a",
  590217817,
  1048576,
  "0c938ea61342770594eeff2e5382da3cdae0d568625f9100eb878171cc762aa3"
 ],
 [
  "featenabler_a",
  591266465,
  131072,
  "df797c493f9dd9636933693db1acaea9951cff0552febb95a3e7c24ebbc3ce85"
 ],
 [
  "hyp_a",
  591397601,
  8388608,
  "7a14cd20fb9ddbcd08d999db026f0d940bdc283611082119b4e57f8987047e18"
 ],
 [
  "keymaster_a",
  599786279,
  1048576,
  "9125c0d8f382964fcd2b927c40c02b032eeac7b1b121064840d2bd9297d60a49"
 ],
 [
  "uefisecapp_a",
  600834926,
  2097152,
  "2ba415a5e7f71eb673101ad0ae57294de585018300b53f518ae01507412ec853"
 ],
 [
  "tz_a",
  602932141,
  4194304,
  "b366c8c08ea8a11ea4247e387a92f1d58c37087acfcd70e1f9cea88bd5c665cf"
 ],
 [
  "abl_a",
  607126509,
  2097152,
  "e6a4d2715c47274143845f661f49488613a59d8d12b135061dfd72ef4551e156"
 ],
 [
  "xbl_config_a",
  609223732,
  8343552,
  "66401110579e12b2e561d494f49db897e46924dff635d40e199b654394f4d534"
 ],
 [
  "xbl_a",
  617567348,
  8388608,
  "f31e8286bfbe2aa625767840cb45a5934e161d0916358f32be20e125d04d9cd7"
 ],
 [
  "dtbo_a",
  625956021,
  33554432,
  "a58d4e780448ef6a7aade704d4e27b993e8e7d9863175ef4002d614a7c15b1e9"
 ],
 [
  "vendor_boot_a",
  659510525,
  100663296,
  "9fc1ba4fedbd14b6e210b697836e8e32eb841f25c87b71b19ed9ccff3804c276"
 ],
 [
  "boot_a",
  760173886,
  201326592,
  "98112d9aabe724c4dec7ca6c2c2c320af56054060c5e65a06f8aa941852f5822"
 ],
 [
  "vbmeta_system_a",
  961500552,
  131072,
  "4ccacef5670e56f0f846b3e2f4c8621e1ddd9f7799cde8df4414e9cafb58b561"
 ],
 [
  "vbmeta_a",
  961631691,
  131072,
  "8523e06f6597ac027075bfb63fc18b3ca6a2e31787a9f57a173bc05981b20a56"
 ],
 [
  "super",
  961762829,
  9126805504,
  "1be2007b050266095113dda3080e882d82eed281652167a4e68806334280932b"
 ]
]
'@
$tools = ConvertFrom-Json -InputObject '{"platform-tools/fastboot.exe":"04a4105ecbd9407e1dd65d6e7301b62ae96fdbd64ece3ce8cddb8059193abbeb","platform-tools/AdbWinApi.dll":"9a56e72fe1372cb722a80c00b79dcecf2b37165884e470ed05f00c668c0043b0","platform-tools/AdbWinUsbApi.dll":"5e77ccb2f25cd3a97553745adf1cd28a5fe8137cf64613b7fef9c6f92ff91f37","platform-tools/libwinpthread-1.dll":"055f5a8693720186e21bfd35f68aead1510f1a7d104f8cd8485c0ed6bcb42a94","platform-tools/NOTICE.txt":"b319ee2dc88f5d38b0921b0349bf6f7a1f7b30453ecef2180a74989503d7f704","platform-tools/source.properties":"382f8b27c4af692501671a83e725217629c45883cfedeb29a1a3fd8e5b191677"}'
$handles = New-Object 'System.Collections.Generic.List[System.IO.FileStream]'
function Confirm-LocalFile([string]$Relative, [string]$Expected, [long]$Length) {
    $full = Join-Path -Path $PSScriptRoot -ChildPath $Relative
    $file = [System.IO.File]::Open($full, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    $handles.Add($file)
    if ($Length -gt 0 -and $file.Length -ne $Length) { throw "Wrong size for $Relative" }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $value = [BitConverter]::ToString($sha.ComputeHash($file)).Replace('-','') }
    finally { $sha.Dispose() }
    if ($value -ne $Expected) { throw "Wrong SHA-256 for $Relative" }
    Write-Host "OK   $Relative"
}
function Invoke-BootTool([string[]]$Parameters, [int]$Seconds = 25) {
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = Join-Path -Path $PSScriptRoot -ChildPath 'platform-tools\fastboot.exe'
    $start.WorkingDirectory = $PSScriptRoot
    foreach ($p in $Parameters) {
        if ($p -notmatch '^[a-zA-Z0-9_.\\:/-]+$') { throw 'Invalid fastboot argument.' }
    }
    $start.Arguments = $Parameters -join ' '
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = [System.Diagnostics.Process]::Start($start)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if ($Seconds -gt 0) {
            if (-not $process.WaitForExit(1000*$Seconds)) {
                $process.Kill()
                throw 'USB read timed out.'
            }
        } else { $process.WaitForExit() }
        $text = $stdout.Result + [Environment]::NewLine + $stderr.Result
        if ($process.ExitCode -ne 0 -or $text -match '(?i)FAILED|no link|error:') { throw "Fastboot error. $text" }
        return $text.Trim()
    } finally { $process.Dispose() }
}
function Get-BootValue([string]$Variable) {
    Start-Sleep -Milliseconds 550
    $result = Invoke-BootTool -Parameters @('-s',$serialId,'getvar',$Variable)
    $pattern = '(?m)^(?:\(bootloader\)\s*)?' + [regex]::Escape($Variable) + ':\s*([^\s]+)\s*$'
    if ($result -notmatch $pattern) { throw "Cannot confirm $Variable" }
    return $Matches[1]
}
function Confirm-Phone {
    $expected = [ordered]@{'product'='psyche';'current-slot'='a';'unlocked'='yes';'is-userspace'='no';'slot-successful:a'='yes';'slot-unbootable:a'='no';'snapshot-update-status'='none'}
    foreach ($item in $expected.GetEnumerator()) {
        if ((Get-BootValue $item.Key) -cne $item.Value) { throw "Stopped at $($item.Key)" }
    }
    $raw = Get-BootValue 'battery-voltage'
    if ($raw -notmatch '^[0-9]{4,7}$') { throw 'Cannot confirm battery voltage.' }
    $mv = [long]$raw
    if ($mv -gt 1000000) { $mv = $mv / 1000 }
    if ($mv -lt 3750 -or $mv -gt 4600) { throw 'Battery voltage outside the expected range.' }
    foreach ($row in $layout) {
        $part = $row[0]
        $size = Get-BootValue "partition-size:$part"
        if ($size -notmatch '^0x[0-9a-f]+$' -or [Convert]::ToInt64($size.Substring(2),16) -ne [long]$row[2]) {
            throw "Partition size does not match $part"
        }
    }
}
function Confirm-WipeSize {
    foreach ($name in @('metadata','userdata')) {
        $raw = Get-BootValue "partition-size:$name"
        if ($raw -notmatch '^0x[0-9a-f]+$') { throw "Cannot confirm $name size." }
        $bytes = [Convert]::ToInt64($raw.Substring(2),16)
        if (($name -eq 'metadata' -and ($bytes -lt 8MB -or $bytes -gt 1GB)) -or
            ($name -eq 'userdata' -and ($bytes -lt 64GB -or $bytes -gt 256GB))) {
            throw "Unexpected $name size. Nothing will be erased."
        }
    }
}
function Invoke-DataErase {
    param([ValidateSet('userdata','metadata')][string]$Target)
    Write-Host "Erasing $Target as confirmed."
    $reply = Invoke-BootTool -Parameters @('-s',$serialId,'erase',$Target) -Seconds 0
    if ($reply -notmatch 'Erasing' -or $reply -notmatch 'OKAY' -or $reply -notmatch 'Finished') {
        throw "Incomplete erase for $Target. Stay in Fastboot."
    }
}
function Confirm-OnePhone {
    $list = Invoke-BootTool -Parameters @('devices')
    if ($list -notmatch '^([a-zA-Z0-9_-]+)\s+fastboot$' -or $Matches[1] -cne $serialId) {
        throw 'Device disconnected or changed.'
    }
}
try {
    Write-Host 'Xiaomi 12X CN 2112123AC | ENG52 FULL | OS4.0.100.1.XLDCNXM Beta'
    Write-Host 'Selenopolis Nephele & Codex Astra | Skyward by Kirk Lin'
    if ($layout.Count -ne 23 -or (($layout | ForEach-Object { $_[0] }) -join ',') -cne 'bluetooth_a,dsp_a,modem_a,imagefv_a,qupfw_a,aop_a,devcfg_a,cmnlib_a,cmnlib64_a,featenabler_a,hyp_a,keymaster_a,uefisecapp_a,tz_a,abl_a,xbl_config_a,xbl_a,dtbo_a,vendor_boot_a,boot_a,vbmeta_system_a,vbmeta_a,super') {
        throw 'Unrecognized layout.'
    }
    foreach ($tool in $tools.PSObject.Properties) { Confirm-LocalFile $tool.Name $tool.Value 0 }
    foreach ($row in $layout) {
        $image = 'images\' + ($row[0] -replace '_a$','') + '.img'
        Confirm-LocalFile $image $row[3] ([long]$row[2])
    }
    if (-not $Install) { Write-Host 'PASS. Offline verification only. No phone commands.'; return }
    Write-Warning 'FULL writes 17 base firmware images including XBL, ABL, TZ and modem, then 5 boot images and shared super LAST.'
    Write-Warning 'Only for the tested CN 2112123AC firmware family and unlocked slot A. No cross-flash or downgrade. Power loss can brick the phone.'
    Write-Host '1  KEEP user data and internal storage / 保留数据'
    Write-Host '2  ERASE all user data, internal storage and metadata / 清除全部用户数据和内部存储'
    Write-Host '0  Cancel / 取消'
    $mode = Read-Host 'Choose 1, 2 or 0 (empty cancels)'
    if ($mode -cnotin @('1','2')) { throw 'Cancelled before writing.' }
    $wipe = $mode -ceq '2'
    $phrase = 'FLASH PSYCHE CN A KEEP'
    if ($wipe) {
        Write-Warning 'All photos, apps, accounts, keys and files on internal storage will be lost after successful flashing.'
        $phrase = 'FLASH PSYCHE CN A ERASE'
    }
    $list = Invoke-BootTool -Parameters @('devices')
    if ($list -notmatch '^([a-zA-Z0-9_-]+)\s+fastboot$') { throw 'Connect one unlocked Xiaomi 12X CN in bootloader Fastboot.' }
    $serialId = $Matches[1]
    Start-Sleep -Seconds 2
    Confirm-Phone
    if ($wipe) { Confirm-WipeSize }
    Write-Warning 'Check the firmware baseline in README.txt. A wrong base can prevent even Fastboot. Verify your backup before proceeding.'
    if ((Read-Host "Type exactly $phrase") -cne $phrase) { throw 'Cancelled before writing.' }
    Confirm-OnePhone
    Confirm-Phone
    if ($wipe) { Confirm-WipeSize }
    $count = 0
    foreach ($row in $layout) {
        $part = $row[0]
        $path = 'images\' + ($part -replace '_a$','') + '.img'
        Write-Host "[$($count+1)/23] Writing $part. Keep USB connected."
        $reply = Invoke-BootTool -Parameters @('-s',$serialId,'-S','64M','flash',$part,$path) -Seconds 0
        if ($reply -notmatch 'Writing' -or $reply -notmatch 'OKAY' -or $reply -notmatch 'Finished') { throw "No successful completion for $part" }
        $count++
    }
    if ($count -ne 23 -or $part -cne 'super') { throw 'Incomplete firmware set. No wipe.' }
    if ($wipe) {
        Confirm-OnePhone
        foreach ($check in @('product','current-slot','is-userspace','unlocked','snapshot-update-status')) {
            $wanted = @{'product'='psyche';'current-slot'='a';'is-userspace'='no';'unlocked'='yes';'snapshot-update-status'='none'}
            if ((Get-BootValue $check) -cne $wanted[$check]) { throw 'Device state changed. No wipe.' }
        }
        Confirm-WipeSize
        Invoke-DataErase -Target 'userdata'
        Invoke-DataErase -Target 'metadata'
        Write-Host 'ERASE complete. Userdata and metadata were erased.'
    } else { Write-Host 'KEEP complete. Userdata and metadata were not erased.' }
    Write-Host 'DONE 23/23. No relock, slot change or automatic reboot.'
} catch {
    Write-Warning 'STOP. If writing started, stay in Fastboot and preserve this log. Do not reboot on partial flash.'
    throw
} finally {
    foreach ($file in $handles) { $file.Dispose() }
}