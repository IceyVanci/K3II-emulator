
"""这 10 个顶层函数：是任务入口吗？在 vtable 里吗？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import struct
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
TOPS=[0x02043648,0x0204ADA8,0x0204ADCC,0x0204F150,0x0205378C,
      0x02048C9C,0x0204ADF0,0x0204AE60,0x0204AE98,0x0204AF40]
# 1) 是不是任务入口
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
mains={}
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    m=gc.task_main(slot)
    if m: mains.setdefault(m,[]).append(slot)
print("=== 任务入口匹配 ===")
for t in TOPS:
    print("   0x%08X  任务入口: %s"%(t, mains.get(t,"否")))
# 2) 指针引用
print("")
print("=== 指针引用 ===")
for t in TOPS:
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    print("   0x%08X  %d 个 %s"%(t,len(out),[("0x%08X"%x) for x in out[:5]]))
