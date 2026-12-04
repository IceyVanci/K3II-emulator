
param()
$ErrorActionPreference = 'Continue'
$JAVA_HOME = 'F:\HWD31\jdk-21'
$GHIDRA   = 'F:\HWD31\ghidra_12.1.4_PUBLIC_20260921\ghidra_12.1.4_PUBLIC'
$env:JAVA_HOME = $JAVA_HOME
$env:PATH = "$JAVA_HOME\bin;$env:PATH"
$PROJ = 'F:\gfx100s-emulator\pentax\_ghidra'
New-Item -ItemType Directory -Force -Path $PROJ | Out-Null
$HEADLESS = Join-Path $GHIDRA 'support\analyzeHeadless.bat'
Write-Output "GHIDRA   = $GHIDRA"
Write-Output "HEADLESS = $HEADLESS"
Write-Output "存在: $(Test-Path $HEADLESS)"
Write-Output "PROJ     = $PROJ"
Write-Output "镜像     = $((Get-Item 'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin').Length) 字节"
Write-Output "开始导入与分析 ..."
& $HEADLESS $PROJ K3II -import 'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin' -processor 'ARM:LE:32:Cortex' -loader BinaryLoader -loader-baseAddr 0x02000000 -analysisTimeoutPerFile 3600 -deleteProject 2>&1 | Out-String
Write-Output "=== 退出码 $LASTEXITCODE ==="
