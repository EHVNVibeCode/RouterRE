@echo off
rem c++.cmd - "zig c++" preconfigured for the HV3601P (ARMv7-A soft-float).
setlocal
if "%ZIG%"=="" set "ZIG=C:\dev\toolchains\zig-x86_64-windows-0.17.1\zig.exe"
"%ZIG%" c++ -target arm-linux-musleabi -mcpu=cortex_a9 -mfloat-abi=soft %*
