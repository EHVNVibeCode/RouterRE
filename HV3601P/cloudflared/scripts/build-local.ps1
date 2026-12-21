# Build cloudflared locally for the HV3601P (same flags as CI).
#
#   .\scripts\build-local.ps1                       # latest tag
#   .\scripts\build-local.ps1 -Version 2026.11.0
#   .\scripts\build-local.ps1 -Version 2026.11.0 -Goarm 7   # NOT for this router
#
# Requires: Go (winget install GoLang.Go) + git. No C toolchain needed
# (CGO_ENABLED=0, pure Go).

[CmdletBinding()]
param(
    [string]$Version = 'latest',
    [ValidateSet('5', '7')][string]$Goarm = '5',
    [string]$WorkDir = "$env:TEMP\cloudflared-build",
    [string]$OutDir  = "$PSScriptRoot\..\dist",
    [switch]$Upx,
    [string]$UpxVersion = '5.3.0'
)

$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path $WorkDir, $OutDir | Out-Null

if ($Version -eq 'latest') {
    $tags = git ls-remote --tags --refs https://github.com/cloudflare/cloudflared.git |
            ForEach-Object { ($_ -split '/')[-1] } |
            Where-Object { $_ -match '^\d{4}\.\d{1,2}\.\d{1,2}$' }
    $Version = $tags | Sort-Object { [version]$_ } | Select-Object -Last 1
}
Write-Host "cloudflared version: $Version" -ForegroundColor Cyan

$src = Join-Path $WorkDir "src-$Version"
if (-not (Test-Path $src)) {
    $tar = Join-Path $WorkDir "cf-$Version.tar.gz"
    if (-not (Test-Path $tar)) {
        curl.exe -sSL --retry 3 -o $tar "https://github.com/cloudflare/cloudflared/archive/refs/tags/$Version.tar.gz"
    }
    New-Item -ItemType Directory -Force -Path $src | Out-Null
    tar -xzf $tar -C $src --strip-components=1
}

$env:GOOS = 'linux'
$env:GOARCH = 'arm'
$env:GOARM = $Goarm
$env:CGO_ENABLED = '0'
$env:GOFLAGS = '-mod=readonly'

Push-Location $src
try {
    $out = Join-Path $OutDir 'cloudflared'
    $stamp = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    Write-Host "building (GOARM=$Goarm) ..." -ForegroundColor Cyan
    go build -trimpath -buildvcs=false `
        -ldflags "-s -w -X main.Version=$Version -X main.BuildTime=$stamp" `
        -o $out ./cmd/cloudflared
    if ($LASTEXITCODE -ne 0) { throw "go build failed" }
} finally {
    Pop-Location
}

$bytes = [IO.File]::ReadAllBytes($out)
$eFlags = [BitConverter]::ToUInt32($bytes, 36)
$size = (Get-Item $out).Length

# Go's linker never sets EF_ARM_ABI_FLOAT_SOFT/HARD (always 0x05000002),
# so the float ABI is only visible in the embedded build info.
$buildGoarm = (go version -m $out | Select-String -Pattern 'GOARM=(\d)').Matches.Groups[1].Value
$hardFlag = ($eFlags -band 0x400) -ne 0
$ok = ($buildGoarm -eq $Goarm) -and -not $hardFlag

Write-Host ("built {0} ({1:N0} bytes)  e_flags=0x{2:x8}  GOARM={3}  {4}" -f `
    $out, $size, $eFlags, $buildGoarm, $(if ($ok) { 'soft-float OK' } else { 'WRONG - will crash' })) `
    -ForegroundColor $(if ($ok) { 'Green' } else { 'Red' })
if ($Goarm -eq '5' -and $buildGoarm -ne '5') { throw "build info says GOARM=$buildGoarm, expected 5" }

if ($Upx) {
    $upxPath = $env:UPX
    if (-not $upxPath -or -not (Test-Path $upxPath)) {
        $upxDir = Join-Path $WorkDir "upx-$UpxVersion"
        $upxPath = Get-ChildItem $upxDir -Recurse -Filter upx.exe -ErrorAction SilentlyContinue |
               Select-Object -First 1 -ExpandProperty FullName
        if (-not $upxPath) {
            $zip = Join-Path $WorkDir "upx-$UpxVersion.zip"
            if (-not (Test-Path $zip)) {
                curl.exe -sSL --retry 3 -o $zip "https://github.com/upx/upx/releases/download/v$UpxVersion/upx-$UpxVersion-win64.zip"
            }
            Expand-Archive -Path $zip -DestinationPath $upxDir -Force
            $upxPath = (Get-ChildItem $upxDir -Recurse -Filter upx.exe | Select-Object -First 1).FullName
        }
    }
    $packed = "$out.upx"
    Copy-Item $out $packed -Force
    & $upxPath --best --lzma $packed | Out-Null
    & $upxPath -t $packed | Select-Object -Last 3
    Write-Host ("upx: {0:N0} -> {1:N0} bytes ({2:N1}%)" -f $size, (Get-Item $packed).Length, `
        (100.0 * (Get-Item $packed).Length / $size)) -ForegroundColor Green
}


