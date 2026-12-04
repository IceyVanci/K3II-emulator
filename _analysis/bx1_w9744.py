
"""谁在写 LVS+0x9744？（扫描 movw #0x9744 的代码位置）"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
targets=[]
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    # movw: cond=1110, 0011 0000 imm4 Rd imm12
    if (w & 0x0FF00000)==0x03000000:
        imm16=(((w>>16)&0xF)<<12)|(w & 0xFFF)
        if imm16==0x9744: targets.append((BASE+o,(w>>12)&0xF))
print("movw #0x9744 出现 %d 处"%len(targets))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for a,rd in targets[:10]:
    print("")
    print("=== 0x%08X（Rd=r%d）后续 10 条 ==="%(a,rd))
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+0x28]),a):
        print("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if i.address>=a+0x24: break
