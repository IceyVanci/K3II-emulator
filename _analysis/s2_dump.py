# -*- coding: utf-8 -*-
"""s2_dump.py —— 从 boot 检查点恢复，dump 0x40A00000 区，反推 0x40A02B28 的对象身份。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S

IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
print("恢复后 ins=%d"%c.ins)
def rb(a,n):
    try: return bytes(uc.mem_read(a,n))
    except Exception as e: return None
def u32(a):
    b=rb(a,4)
    return None if b is None else int.from_bytes(b,"little")
def u8(a):
    b=rb(a,1)
    return None if b is None else b[0]

# 先确认字面量槽的内容是 DRAM 指针
for slot in (0x0213E954, 0x0213F5A0, 0x021369CC, 0x0213EB40, 0x0213E99C):
    off=slot-0x02000000
    v=struct.unpack_from("<I", IMG, off)[0]
    print("镜像字面量槽 0x%08X = 0x%08X  (运行时[该址]=%s)"%(
        slot, v, ("0x%08X"%u32(v)) if v and u32(v) is not None else "-"))

# ---- 0x40A02B28 及其邻域 ----
A=0x40A02B28
print("\n===== 0x40A02B28 邻域 (-0x100..+0x100) =====")
base=A-0x100
for row in range(0,0x200,0x10):
    a=base+row
    vals=[u32(a+i) for i in range(0,0x10,4)]
    s=" ".join("--------" if v is None else "%08X"%v for v in vals)
    print(" %08X  %s" % (a, s))

# ---- 整个 0x40A02000..0x40A04000 里的「非零且像指针」的项 ----
print("\n===== 0x40A02B28 所在 4KB 页内所有非零 32 位字 (页 0x%08X) ====="%(A&~0xFFF))
p0=A&~0xFFF
for row in range(0,0x1000,0x10):
    a=p0+row
    vals=[u32(a+i) for i in range(0,0x10,4)]
    if all((v or 0)==0 for v in vals): continue
    print(" %08X  %s" % (a, " ".join("--------" if v is None else "%08X"%v for v in vals)))
