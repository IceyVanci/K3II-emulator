
"""用新板级（DPU 拆分后）重新生成 boot 检查点。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable=True
st=c.run(max_ins=1_140_000_000)
print("stop=%s ins=%d ticks=%d"%(st["stop_reason"],st["instructions"],st["timer_ticks"]))
snap=S.save(c, "boot")
n=S.write("_checkpoints/boot.k3s", snap)
print("已写 _checkpoints/boot.k3s  %d 字节"%n)
