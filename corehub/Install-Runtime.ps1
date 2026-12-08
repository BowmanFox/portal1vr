param(
 [Parameter(Mandatory=$true)][string]$GameRoot,
 [string]$SourceDll=(Join-Path $PSScriptRoot '..\Release\d3d9.dll')
)
$ErrorActionPreference='Stop'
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
New-Item -ItemType Directory -Force -Path $backup | Out-Null
@{installed=$audit;backup=$backup;game=$root;build='Corehub 3916'} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $backup 'installation.json')
Write-Output "Installed and verified $($files.Count) Corehub runtime files. Backup: $backup"
