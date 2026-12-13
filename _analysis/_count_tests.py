
import subprocess, re, sys
out = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "--collect-only"],
                     capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
tot = 0
for line in out.splitlines():
    m = re.match(r"^(\S+?):\s*(\d+)\s*$", line)
    if m:
        tot += int(m.group(2))
print("TOTAL", tot)
