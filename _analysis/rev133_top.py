
"""0x02048E80 是顶层。它是任务入口吗？被谁引用？"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
T=0x02048E80
pat=struct.pack("<I",T); out=[]; k=0
while True:
    j=IMG.find(pat,k)
    if j<0: break
    out.append(BASE+j); k=j+1
print("0x%08X 指针引用: %d 个 %s"%(T,len(out),[("0x%08X"%x) for x in out[:8]]))
# 任务入口匹配
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
hit=[]
for slot in range(96):
    if gc.task_state(slot) is None: break
    m=gc.task_main(slot)
    if m==T: hit.append(slot)
print("作为任务入口: %s"%(hit or "否"))
# 看它开头
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("")
print("=== 0x%08X 起 20 条 ==="%T)
n=0
for i in md.disasm(bytes(IMG[T-BASE:T-BASE+0x60]),T):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    print("0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
    if n>=20: break
