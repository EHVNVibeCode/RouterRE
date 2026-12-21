@echo off
rem cc.cmd - "zig cc" preconfigured for the HV3601P (ARMv7-A soft-float).
rem Used as $env:CC so make/cmake/autotools invoke the right target.
setlocal
if "%ZIG%"=="" set "ZIG=C:\dev\toolchains\zig-x86_64-windows-0.17.1\zig.exe"
"%ZIG%" cc -target arm-linux-musleabi -mcpu=cortex_a9 -mfloat-abi=soft %*
