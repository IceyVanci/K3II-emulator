
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("=== 中断控制器 0xF8100000 关键寄存器（检查点状态）===")
for off,name in [(0x100,"?enable"),(0x104,"?"),(0x108,"?"),(0x10C,"IRQ_STATUS"),(0x110,"IRQ_ACK"),
                 (0x114,"?"),(0x600,"TIMER_LOAD"),(0x604,"TIMER_CMP"),(0x608,"TIMER_CTRL"),(0x60C,"TIMER_ACK")]:
    print("   0x%08X %-12s = 0x%08X"%(0xF8100000+off,name,u32(0xF8100000+off) or 0))
print("")
for d in c.router.devices:
    if getattr(d,"base",None)==0xF8100000:
        print("clkctrl 模型：timer_enable=%s irq_enable_bits=0x%08X pending=0x%X"%(
            getattr(d,"timer_enable",None), getattr(d,"irq_enable_bits",0), getattr(d,"pending",0)))
print("")
print("=== 0xF8100000 前 0x140 的非零寄存器 ===")
for off in range(0,0x140,4):
    v=u32(0xF8100000+off)
    if v: print("   +0x%03X = 0x%08X"%(off,v))
