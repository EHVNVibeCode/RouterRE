# env.ps1 - dot-source this to put the ARM cross toolchain in the current shell.
#
#   . .\env.ps1
#   .\build.ps1 examples\hello.c
#
# Sets:
#   ZIG     full path of zig.exe
#   CC/CXX / AR/RANLIB/STRIP/OBJCOPY   wrappers usable by make/cmake/meson
#   CFLAGS/CXXFLAGS/LDFLAGS            target flags for the router
#
# Target facts (see README.md): ARMv7-A Cortex-A9, EABI5, and the vendor kernel
# is built with CONFIG_VFP=n, so EVERYTHING must be soft-float.

param([switch]$Quiet)

$ErrorActionPreference = 'Stop'

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

function Find-Zig {
    if ($env:ZIG -and (Test-Path $env:ZIG)) { return $env:ZIG }
    foreach ($root in @('C:\dev\toolchains', (Join-Path $scriptRoot '..\..\..\toolchains'))) {
        if (-not (Test-Path $root)) { continue }
        $c = Get-ChildItem -Path $root -Filter 'zig.exe' -Recurse -ErrorAction SilentlyContinue |
             Sort-Object FullName -Descending | Select-Object -First 1
        if ($c) { return $c.FullName }
    }
    throw "zig.exe not found - run .\setup.ps1 first (or set `$env:ZIG)"
}

$zig = Find-Zig
$env:ZIG = $zig

# Wrappers so classic build systems (make, cmake, meson, autotools) work.
$env:CC       = Join-Path $scriptRoot 'bin\cc.cmd'
$env:CXX      = Join-Path $scriptRoot 'bin\c++.cmd'
$env:AR       = "`"$zig`" ar"
$env:RANLIB   = "`"$zig`" ranlib"
$env:STRIP    = "`"$zig`" objcopy --strip-all"
$env:OBJCOPY  = "`"$zig`" objcopy"
$env:ZIG_TARGET = 'arm-linux-musleabi'

# Flags that must never be dropped.
$targetFlags = @(
    '-target', 'arm-linux-musleabi',
    '-mcpu=cortex_a9',
    '-mfloat-abi=soft'
)

$env:CFLAGS   = $targetFlags -join ' '
$env:CXXFLAGS = $targetFlags -join ' '
$env:LDFLAGS  = '-static -Wl,--gc-sections'

if (-not $Quiet) {
    Write-Host "ZIG     = $env:ZIG"
    Write-Host "CC      = $env:CC"
    Write-Host "CXX     = $env:CXX"
    Write-Host "CFLAGS  = $env:CFLAGS"
    Write-Host "LDFLAGS = $env:LDFLAGS"
    Write-Host "version : $(& $zig version)"
}
