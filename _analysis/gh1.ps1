$env:JAVA_HOME='F:\HWD31\jdk-21'
$H='F:\HWD31\ghidra_12.1.4_PUBLIC_20260921\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat'
$PROJ='F:\gfx1000s_typo'
$PROJ='F:\gfx100s-emulator\pentax\_ghidra'
New-Item -ItemType Directory -Force -Path $PROJ | Out-Null
Write-Output '=== 开始导入 ==='
& $H $PROJ K3II -import 'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin' -processor 'ARM:LE:32:Cortex' -loader BinaryLoader -loader-baseAddr 0x02000000 2>&1 | Out-String
Write-Output "=== 退出码 $LASTEXITCODE ==="