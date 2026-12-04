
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
def plausible_dev(v):
    if v is None: return False
    if 0x02000000<=v<0x03100000: return False   # 镜像
    if 0x40000000<=v<0x43000000: return False   # DRAM
    if v<0x1000: return False
    if 0x02A00000<=v<0x02B00000: return False
    return True
print("%-4s %-12s %-12s %-10s %s" % ("n","对象","方法表","主函数","函数里出现的疑似设备地址"))
for n in range(2,29):
    a=BASE+n*STRIDE
    obj=u32(a+0x0C); vt=u32(obj) if obj else None
    main=u32((vt or 0)+8) if vt else None
    devs=[]
    if main:
        for k in range(0,0x200,4):
            v=u32(main+k)
            if plausible_dev(v) and 0x02000000>v or (v and v>=0x10000000):
                if plausible_dev(v):
                    devs.append(v)
    uniq=[]
    for v in devs:
        if v not in uniq: uniq.append(v)
    print("%-4d 0x%08X   0x%08X   0x%08X   %s" % (n,obj or 0,vt or 0,main or 0,
          ", ".join("0x%08X"%v for v in uniq[:6]) or "-"))
