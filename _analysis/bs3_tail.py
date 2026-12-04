
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
out=[]
for i in md.disasm(bytes(IMG[0x024F4DB0-BASE:0x024F4DB0-BASE+0x90]),0x024F4DB0):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(out)>=36: break
print("=== 上传函数后半段 0x024F4DB0 起 ===")
print("\n".join(out))
print("")
# 检查整函数范围有无 svc
lo,hi=0x024F4D14,0x024F4E60
svc=[]
for a in range(lo,hi,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0x0F000000)==0x0F000000: svc.append((a,w))
print("0x%08X-0x%08X 范围内的 svc 指令: %s"%(lo,hi,svc if svc else "无"))
