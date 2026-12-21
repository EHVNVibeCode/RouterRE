# setup.ps1 - install the cross toolchain used for the HV3601P (ZTE ZX279128S, ARMv7).
#
# Downloads Zig (which ships clang + musl libc sources, so it can emit fully
# static Linux/ARM binaries without a separate sysroot) and unpacks it.
#
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
#
# Zig is installed outside the repo by default (C:\dev\toolchains) because it is
# ~400 MB; the repo only keeps the scripts and examples.

[CmdletBinding()]
param(
    [string]$InstallDir = 'C:\dev\toolchains',
    [string]$Version    = '0.17.1'
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$zipName = "zig-x86_64-windows-$Version.zip"
$zigDir  = Join-Path $InstallDir "zig-x86_64-windows-$Version"
$zigExe  = Join-Path $zigDir 'zig.exe'

if (Test-Path $zigExe) {
    Write-Host "already installed: $(& $zigExe version) at $zigExe"
    exit 0
}

$zipPath = Join-Path $InstallDir $zipName
if (-not (Test-Path $zipPath)) {
    $url = "https://ziglang.org/download/$Version/$zipName"
    Write-Host "downloading $url"
    curl.exe -sSL --max-time 1800 -o $zipPath $url
}
$size = (Get-Item $zipPath).Length
Write-Host "archive: $zipPath ($size bytes)"

Write-Host "extracting ..."
tar -xf $zipPath -C $InstallDir

if (-not (Test-Path $zigExe)) { throw "zig.exe not found after extraction: $zigExe" }
Write-Host "installed: $(& $zigExe version)"
Write-Host ""
Write-Host "next:  . .\env.ps1   then   .\build.ps1 examples\hello.c"
