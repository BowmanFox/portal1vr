param(
 [Parameter(Mandatory=$true)][string]$GameRoot,
 [string]$SourceDll=''
)
$ErrorActionPreference='Stop'
# Windows PowerShell 5.1 leaves $PSScriptRoot empty inside parameter defaults.
if(!$SourceDll){$SourceDll=Join-Path $PSScriptRoot '..\Release\d3d9.dll'}
$root=(Resolve-Path -LiteralPath $GameRoot).Path
$repo=Split-Path -Parent $PSScriptRoot
# The Jul 28 2009 package (Portal_2\game) and the older Overwatch package both
# work; select the folder that holds hl2.exe and portal2\bin\Client.dll.
if (!(Test-Path -LiteralPath (Join-Path $root 'hl2.exe')) -or !(Test-Path -LiteralPath (Join-Path $root 'portal2\bin\Client.dll'))) {throw 'Select the native 2009 Corehub game folder (the one containing hl2.exe).'}
# Overwatch package hash first, then the Jul 28 2009 package's. The client,
# server and engine differ only by loader patches outside every address the
# runtime hooks or reads (L4D2VR/corehub_vr.cpp Fingerprint).
$expected=@{
 'portal2\bin\Client.dll'=@('329b788ff0c5e744403086eea7e455c2c113344371f072a0829dbd4f731a3d4b','af731c2491e17479e6036799897f6f5b41df416b01d977857e5e9a3902beaa36')
 'portal2\bin\Server.dll'=@('1dc9c9ac0e12511b21beac4c183462df53b504920421e52e66e96e926659c948','e1ffeecea5438c057f3e82612e8cd218b71c28b76c0091163bbb7b16c50d1be8')
 'bin\engine.dll'=@('f2b2b02abdf9504ec77708e0205a02f33e7ef8e3e6fd2e81423adfa4533ad228','7e39efdf3907e5b25e8d20c124d03efaf226ecd6c408829b1c0a823d96bc0d8c')
 'bin\MaterialSystem.dll'='a7d83e3549a93f8918b4a92d41dc6124f018b2785a8a70f9c2ed12fcd66ae276'
 'bin\shaderapidx9.dll'='7b86f32602fe813b0ee03debbc45c4b184ed01c92f2e2b5667f4ca9d76f67ffc'
}
foreach($item in $expected.GetEnumerator()) {
 if(@($item.Value) -notcontains (Get-FileHash -LiteralPath (Join-Path $root $item.Key) -Algorithm SHA256).Hash) {throw "Unsupported Corehub binary: $($item.Key)"}
}
$running=Get-CimInstance Win32_Process -Filter "Name='hl2.exe'" | Where-Object {$_.ExecutablePath -and $_.ExecutablePath.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)}
if($running){throw 'Close this Corehub game before installing the runtime.'}
$files=@{'bin\d3d9.dll'=(Resolve-Path -LiteralPath $SourceDll).Path;'bin\openvr_api.dll'=(Join-Path $repo 'thirdparty\openvr\bin\win32\openvr_api.dll')}
foreach($file in Get-ChildItem -LiteralPath (Join-Path $repo 'L4D2VR\SteamVRActionManifest') -File -Filter '*.json') {
 $files['bin\VR\SteamVRActionManifest\'+$file.Name]=$file.FullName
}
foreach($profile in @('bowman_singleplayer','bowman_coop')) {
 if(Test-Path -LiteralPath (Join-Path $root "$profile\gameinfo.txt")) {
  $launcher=if($profile -eq 'bowman_singleplayer'){'Launch Bowman Single-player.cmd'}else{'Launch Bowman Co-op.cmd'}
  $files[$launcher]=Join-Path $PSScriptRoot ('launchers\'+$launcher)
  foreach($file in Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'runtime-assets\models\weapons') -File) {
   $files["$profile\models\weapons\"+$file.Name]=$file.FullName
  }
 }
}
foreach($source in $files.Values){if(!(Test-Path -LiteralPath $source)){throw "Missing runtime file: $source"}}
$backup=Join-Path $root ('corehub_vr_backups\'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
$audit=@()
foreach($item in $files.GetEnumerator()) {
 $target=Join-Path $root $item.Key
 if(Test-Path -LiteralPath $target){$copy=Join-Path $backup $item.Key;New-Item -ItemType Directory -Force -Path (Split-Path $copy) | Out-Null;Copy-Item -LiteralPath $target -Destination $copy}
 New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
 Copy-Item -LiteralPath $item.Value -Destination $target
 $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
 if($hash -ne (Get-FileHash -LiteralPath $item.Value -Algorithm SHA256).Hash){throw "Installed hash mismatch: $target"}
 $audit+=@{path=$item.Key;sha256=$hash}
}
# tier0 takes the processor count from GetSystemInfo, and the engine and tools
# overrun fixed per-thread arrays on PCs with many logical CPUs (32: datacache.dll
# crashes while loading a map). Three byte changes cap the physical and logical
# counts at 4 right after GetCPUInformation fills them in: the epilogue at
# 0x2be7 jumps to 25 bytes of .text padding at 0x250d0 (clamp, then the original
# epilogue), and .text's virtual size grows to cover them. Restoring the backup
# copy of bin\tier0.dll undoes it.
function ConvertFrom-Hex([string]$hex){[byte[]]$out=for($i=0;$i -lt $hex.Length;$i+=2){[Convert]::ToByte($hex.Substring($i,2),16)};,$out}
$tier0=Join-Path $root 'bin\tier0.dll'
$tier0Builds=@{
 'A5FE7685D7B8FC68D1EE320D0D29DA6D25CF3BB1B706D127ECD4FC56C0DB3E81'='CDF97EA126C61383352F0DB9CE915784DE8FAF38C247B88E7BE88DA730F0918F' # Jul 28 2009
 'EF0DA9D93BA7CAC265DB82EBFF189C6568A121A366CE28D256772D4AB9579CF1'='FDA946020A5C3295A5D0E1C073F974483CFA0F6BE201CCD5730FEFC282093374' # Overwatch
}
$tier0Hash=(Get-FileHash -LiteralPath $tier0 -Algorithm SHA256).Hash
if($tier0Builds.ContainsValue($tier0Hash)){
 $tier0State='tier0.dll already patched'
}elseif($tier0Builds.ContainsKey($tier0Hash)){
 $bytes=[IO.File]::ReadAllBytes($tier0)
 foreach($p in @(@(0x2be7,'5b8be55dc3','e9e4240200'),@(0x250d0,('00'*25),'807805047604c6400504807806047604c64006045b8be55dc3'),@(0x1e8,'be400200','e9400200'))){
  $old=ConvertFrom-Hex $p[1];$new=ConvertFrom-Hex $p[2]
  for($i=0;$i -lt $old.Length;$i++){if($bytes[$p[0]+$i] -ne $old[$i]){throw ('tier0.dll differs at 0x{0:x}' -f ($p[0]+$i))}}
  [Array]::Copy($new,0,$bytes,$p[0],$new.Length)
 }
 $copy=Join-Path $backup 'bin\tier0.dll';New-Item -ItemType Directory -Force -Path (Split-Path $copy) | Out-Null;Copy-Item -LiteralPath $tier0 -Destination $copy
 [IO.File]::WriteAllBytes($tier0,$bytes)
 $tier0Hash=(Get-FileHash -LiteralPath $tier0 -Algorithm SHA256).Hash
 if(!$tier0Builds.ContainsValue($tier0Hash)){Copy-Item -LiteralPath $copy -Destination $tier0 -Force;throw 'The tier0.dll patch produced an unexpected file; the original was put back.'}
 $audit+=@{path='bin\tier0.dll';sha256=$tier0Hash;patch='CPU count capped at 4'}
 $tier0State='tier0.dll patched (CPU count capped at 4)'
}else{
 $tier0State='tier0.dll left unchanged (unknown build)'
 Write-Warning 'bin\tier0.dll is not a known 2009 Corehub build and was left unchanged. On PCs with many logical CPUs the game may crash while loading a map.'
}
New-Item -ItemType Directory -Force -Path $backup | Out-Null
@{installed=$audit;backup=$backup;game=$root;build='Corehub 3916'} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $backup 'installation.json')
Write-Output "Installed and verified $($files.Count) Corehub runtime files; $tier0State. Backup: $backup"
