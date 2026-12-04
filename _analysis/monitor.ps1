cd F:\gfx100s-emulator\pentax
$PY='C:\Users\16454\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$end = (Get-Date).AddMinutes(175)
$n = 0
while ((Get-Date) -lt $end) {
  $n++
  $t = Get-Date -Format 'HH:mm:ss'
  $out = & $PY -u _analysis\check_all.py --fast 2>&1 | Select-Object -Last 1
  $line = "$t  #$n  $out"
  Add-Content -Path _analysis\monitor.log -Value $line -Encoding UTF8
  Start-Sleep -Seconds 780
}
Add-Content -Path _analysis\monitor.log -Value ((Get-Date -Format 'HH:mm:ss') + '  monitor 结束') -Encoding UTF8
