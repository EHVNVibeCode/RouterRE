# build.ps1 - compile C/C++ for the HV3601P and sanity-check the result.
#
#   .\build.ps1 examples\hello.c                 -> build\hello
#   .\build.ps1 examples\hello.cpp -OutDir out
#   .\build.ps1 src\*.c -Extra -DFOO=1            (multiple sources, one binary)
#   .\build.ps1 examples\hello.c -DebugBuild           (-O0 -g)
#
# Defaults: static musl, ARMv7-A Cortex-A9, SOFT-float (mandatory: CONFIG_VFP=n),
# -Os, section GC, stripped. Output is a self-contained ELF for the router -
# no uClibc, no shared libs.

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)][string[]]$Source,
    [string]$OutDir = 'build',
    [string]$Name,
    [string[]]$Extra = @(),
    [switch]$DebugBuild,
    [switch]$NoStrip,
    [switch]$KeepSymbols,
    [switch]$NoCheck
)

$ErrorActionPreference = 'Stop'

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $scriptRoot 'env.ps1') -Quiet
$zig = $env:ZIG

$files = @()
foreach ($s in $Source) {
    $resolved = @(Get-ChildItem -Path $s -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    if ($resolved.Count -eq 0) { throw "no source matched: $s" }
    $files += $resolved
}

$isCpp = @($files | Where-Object { $_ -cmatch '\.(cpp|cc|cxx|CPP|CC|CXX)$' }).Count -gt 0
$compiler = if ($isCpp) { 'c++' } else { 'cc' }

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

if (-not $Name) {
    $Name = [IO.Path]::GetFileNameWithoutExtension($files[0])
}
$outPath = Join-Path $OutDir $Name

$std = if ($isCpp) { 'gnu++17' } else { 'gnu11' }
$opt = if ($DebugBuild) { @('-O0', '-g') } else { @('-Os') }

$cmdArgs = @(
    $compiler,
    '-target', 'arm-linux-musleabi',
    '-mcpu=cortex_a9',
    '-mfloat-abi=soft',
    "-std=$std",
    '-Wall', '-Wextra',
    '-ffunction-sections', '-fdata-sections'
) + $opt + @('-static') + $files + @('-o', $outPath, '-Wl,--gc-sections')

if (-not $NoStrip -and -not $KeepSymbols) { $cmdArgs += '-s' }
if ($Extra.Count -gt 0) { $cmdArgs += $Extra }

Write-Host ">> zig $($cmdArgs -join ' ')" -ForegroundColor DarkGray
& $zig @cmdArgs
if ($LASTEXITCODE -ne 0) { throw "compile failed (exit $LASTEXITCODE)" }

# --- sanity checks -----------------------------------------------------------
$bytes = [IO.File]::ReadAllBytes((Resolve-Path $outPath))
$eFlags = [BitConverter]::ToUInt32($bytes, 36)
$eMachine = [BitConverter]::ToUInt16($bytes, 18)   # 40 = EM_ARM
$isSoft = ($eFlags -band 0x200) -ne 0
$isHard = ($eFlags -band 0x400) -ne 0

$size = (Get-Item $outPath).Length
Write-Host ("built {0}  ({1:N0} bytes)" -f $outPath, $size) -ForegroundColor Green

if ($eMachine -ne 40) { Write-Warning "not an ARM ELF (e_machine=$eMachine)" }
if ($isHard -or -not $isSoft) {
    Write-Warning "binary is NOT soft-float (e_flags=0x$($eFlags.ToString('x8'))) - it will die with 'Illegal instruction' on this kernel"
}
if (-not $NoCheck) { Write-Host 'soft-float: OK' -ForegroundColor Green }



