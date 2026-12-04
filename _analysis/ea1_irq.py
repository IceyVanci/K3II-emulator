
"""看检查点里中断使能位有哪些（哪些外设中断是打开的）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
# 时钟/中断控制器 0xF8100000 起
print("=== 0xF8100000 块前 0x40 字 ===")
for k in range(16):
    a=0xF8100000+k*4
    print("   0x%08X = 0x%08X"%(a,u32(a) or 0))
print("")
print("=== 0xF8100100 起（IRQ 状态/使能）===")
for k in range(12):
    a=0xF8100100+k*4
    print("   0x%08X = 0x%08X"%(a,u32(a) or 0))
print("")
# 找中断使能寄存器：设备里 clkctrl 有 irq_enable_bits
for d in c.router.devices:
    if type(d).__name__ in ("ClockBlock","ClockHandshake"):
        print("设备 %s base=0x%08X size=0x%X"%(type(d).__name__,d.base,d.size))
        for attr in dir(d):
            if "irq" in attr.lower() or "enable" in attr.lower():
                try: print("   %s = %s"%(attr,getattr(d,attr)))
                except Exception: pass
