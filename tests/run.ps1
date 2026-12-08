param([string]$PortalClient = '', [string]$PortalGunModel = '', [string]$PortalServer = '')
$ErrorActionPreference='Stop'
if (-not (Get-Command cl.exe -ErrorAction SilentlyContinue)) { throw 'Run this from an x86 Native Tools Command Prompt for Visual Studio.' }
$repository=Split-Path -Parent $PSScriptRoot
& python (Join-Path $PSScriptRoot 'ragdoll-bones.py')
if ($LASTEXITCODE -ne 0) { throw 'Compiled ragdoll bone validation failed.' }
$output=Join-Path $PSScriptRoot 'bin'
New-Item -ItemType Directory -Force $output | Out-Null
& cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od /DWIN32 /DNOMINMAX /D_CRT_SECURE_NO_WARNINGS "/I$repository\L4D2VR" "/I$repository\L4D2VR\sdk" (Join-Path $PSScriptRoot 'abi.cpp') "/Fe$output\abi.exe" "/Fo$output\abi.obj"
if ($LASTEXITCODE -ne 0) { throw 'ABI test build failed.' }
& (Join-Path $output 'abi.exe')
if ($LASTEXITCODE -ne 0) { throw 'ABI tests failed.' }
& cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od /DWIN32 /DNOMINMAX /D_CRT_SECURE_NO_WARNINGS "/I$repository\L4D2VR" "/I$repository\L4D2VR\sdk" (Join-Path $PSScriptRoot 'portal-crosshair.cpp') "/Fe$output\portal-crosshair.exe" "/Fo$output\portal-crosshair.obj"
if ($LASTEXITCODE -ne 0) { throw 'Portal crosshair test build failed.' }
& (Join-Path $output 'portal-crosshair.exe')
if ($LASTEXITCODE -ne 0) { throw 'Portal crosshair tests failed.' }
& cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od /DWIN32 /DNOMINMAX /D_CRT_SECURE_NO_WARNINGS "/I$repository\L4D2VR" "/I$repository\L4D2VR\sdk" (Join-Path $PSScriptRoot 'overhead-carry-calibration.cpp') "/Fe$output\overhead-carry-calibration.exe" "/Fo$output\overhead-carry-calibration.obj"
if ($LASTEXITCODE -ne 0) { throw 'Overhead/carry/calibration test build failed.' }
if ($PortalClient -and $PortalServer) {
    & (Join-Path $output 'overhead-carry-calibration.exe') $PortalClient $PortalServer
} else { & (Join-Path $output 'overhead-carry-calibration.exe') }
if ($LASTEXITCODE -ne 0) { throw 'Overhead/carry/calibration regressions failed.' }
& cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od /DWIN32 /DNOMINMAX /D_CRT_SECURE_NO_WARNINGS "/I$repository\L4D2VR" "/I$repository\L4D2VR\sdk" (Join-Path $PSScriptRoot 'portal-camera.cpp') "/Fe$output\portal-camera.exe" "/Fo$output\portal-camera.obj"
if ($LASTEXITCODE -ne 0) { throw 'Portal camera test build failed.' }
if ($PortalClient) { & (Join-Path $output 'portal-camera.exe') $PortalClient }
else { & (Join-Path $output 'portal-camera.exe') }
if ($LASTEXITCODE -ne 0) { throw 'Portal camera tests failed.' }
if ($PortalClient) {
    & cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od /DWIN32 /DNOMINMAX /D_CRT_SECURE_NO_WARNINGS "/I$repository\L4D2VR" "/I$repository\L4D2VR\sdk" (Join-Path $PSScriptRoot 'portal-client-layout.cpp') "/Fe$output\portal-client-layout.exe" "/Fo$output\portal-client-layout.obj"
    if ($LASTEXITCODE -ne 0) { throw 'Portal client layout test build failed.' }
    & (Join-Path $output 'portal-client-layout.exe') $PortalClient
    if ($LASTEXITCODE -ne 0) { throw 'Installed Portal client layout is not supported by the portal-aware trace.' }
}
if ($PortalGunModel) {
    & cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od /DWIN32 /DNOMINMAX /D_CRT_SECURE_NO_WARNINGS "/I$repository\L4D2VR" "/I$repository\L4D2VR\sdk" (Join-Path $PSScriptRoot 'gun-model-attachments.cpp') "/Fe$output\gun-model-attachments.exe" "/Fo$output\gun-model-attachments.obj"
    if ($LASTEXITCODE -ne 0) { throw 'Gun attachment test build failed.' }
    & (Join-Path $output 'gun-model-attachments.exe') $PortalGunModel
    if ($LASTEXITCODE -ne 0) { throw 'Compiled gun attachment tests failed.' }
}
& cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od "/I$repository\L4D2VR" (Join-Path $PSScriptRoot 'corehub.cpp') "/Fe$output\corehub.exe" "/Fo$output\corehub.obj"
if ($LASTEXITCODE -ne 0) { throw 'Corehub regression build failed.' }
& (Join-Path $output 'corehub.exe')
if ($LASTEXITCODE -ne 0) { throw 'Corehub regression checks failed.' }
& cl.exe /nologo /std:c++17 /EHsc /RTC1 /Od "/I$repository\L4D2VR" (Join-Path $PSScriptRoot 'corehub-crosshair.cpp') "/Fe$output\corehub-crosshair.exe" "/Fo$output\corehub-crosshair.obj"
if ($LASTEXITCODE -ne 0) { throw 'Corehub crosshair test build failed.' }
& (Join-Path $output 'corehub-crosshair.exe')
if ($LASTEXITCODE -ne 0) { throw 'Corehub crosshair tests failed.' }
