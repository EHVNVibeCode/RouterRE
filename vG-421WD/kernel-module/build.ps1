param([string]$Src = "src\mtdadd.c", [string]$Out = "build\mtdadd.ko")

$ErrorActionPreference = "Stop"
$zig = "C:\dev\toolchains\zig-x86_64-windows-0.17.1\zig.exe"
if (-not (Test-Path $zig)) { throw "Zig not found: $zig" }

$args = @(
    "cc",
    "-target", "mips-linux-gnu",
    "-mcpu=mips32r2",
    "-fno-pic",
    "-fno-common",
    "-ffreestanding",
    "-fno-builtin",
    "-nostdlib",
    "-Os",
    "-Wno-unused-variable",
    "-I", "headers",
    "-c", $Src,
    "-o", $Out
)

& $zig @args
if ($LASTEXITCODE -ne 0) { throw "build failed" }

& "C:\Users\EHVN\AppData\Local\Programs\Python\Python312\python.exe" "tools\inspect_ko.py" $Out
