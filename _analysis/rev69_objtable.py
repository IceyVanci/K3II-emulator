
"""复核：内核对象表到底多大？等待对象 0x40A03F88 是否真是对象？"""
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
print("表容量单元 [0x403080D8] = 0x%X"%(u32(0x403080D8) or 0))
print("表基址指针 [0x403080DC] = 0x%08X"%(u32(0x403080DC) or 0))
print("")
for h in (0x9A, 0x13E, 0xD2, 0xD3):
    a=0x40A01808+(h-1)*0x20
    print("句柄 0x%03X -> 对象 0x%08X : +0=0x%08X +4=0x%08X +8=0x%08X +0x10=0x%08X"%(
        h,a,u32(a) or 0,u32(a+4) or 0,u32(a+8) or 0,u32(a+0x10) or 0))
print("")
print("=== 扫一遍对象表，看句柄字段自洽的最大下标 ===")
mx=0; bad=0
for h in range(1,420):
    a=0x40A01808+(h-1)*0x20
    hv=u32(a+8)
    if hv==h: mx=h
    elif hv not in (0,None): bad+=1
print("  自洽的最大句柄 = 0x%X (%d)"%(mx,mx))
print("  不自洽的非零句柄数 = %d"%bad)
print("")
print("=== 0x40A03228 - 0x40A04000 区间抽样 ===")
for a in range(0x40A03228,0x40A04000,0x20):
    hv=u32(a+8)
    if hv:
        print("   0x%08X: 句柄字段=0x%X"%(a,hv))
