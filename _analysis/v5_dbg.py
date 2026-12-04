
import sys, os, subprocess, pathlib, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
p = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "--collect-only"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print("returncode:", p.returncode)
print("stdout len:", len(p.stdout or ""), " stderr len:", len(p.stderr or ""))
print("stdout 头 300:", repr((p.stdout or "")[:300]))
print("stderr 尾 300:", repr((p.stderr or "")[-300:]))
# CLI 默认值解析
src = open(ROOT/"k3ii"/"cli"/"run.py", encoding="utf-8").read()
for ln in src.splitlines():
    if "--timer-irq" in ln and "default" in ln:
        print("CLI 行:", ln.strip()[:120])
        m = re.search(r"default\s*=\s*([^,)]+)", ln)
        print("  解析到:", m.group(1).strip() if m else None)
