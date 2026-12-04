
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
BASE=0x409F8008; STRIDE=0xF0
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def devaddr(v):
    if v is None: return False
    if 0xC0000000<=v<0xE0000000: return True      # 外设块 C/D 区
    if 0x20000000<=v<0x21000000: return True
    if 0x30000000<=v<0x30030000: return True
    if 0xF8000000<=v<0xFFFF0000: return True
    if 0xCF000000<=v<0xCF010000: return True
    return False
print("%-4s %-12s %s" % ("n","主函数","引用到的设备地址（字面量）"))
for n in range(2,29):
    a=BASE+n*STRIDE
    obj=u32(a+0x0C); vt=u32(obj) if obj else None
    main=u32((vt or 0)+8) if vt else None
    devs=[]
    if main:
        for k in range(0,0x400,4):
            v=u32(main+k)
            if devaddr(v) and v not in devs: devs.append(v)
    print("%-4d 0x%08X   %s" % (n, main or 0,
          ", ".join("0x%08X"%v for v in devs[:8]) or "(前 1 KiB 内没有设备字面量)"))
