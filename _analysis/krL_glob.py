
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def fnstart(a,n=0x800):
    for k in range(a-BASE, max(0,a-BASE-n), -4):
        w=struct.unpack_from("<I",IMG,k)[0]
        if (w & 0xFFFF4000)==0xE92D4000: return BASE+k
    return None
WANT={0x40409A10:"全局结构(DPU访问)",0x40409A14:"结构+4 (数据/寄存器指针)",0x40409A18:"结构+8 (状态字节指针)"}
print("=== 谁引用 0x40409A10/14/18 ===")
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if w in WANT:
        o2=o  # 数据字在镜像里 -> 找 ldr 字面量引用它的指令
        for k in range(max(0,o-0x2000)&~3, min(N-4,o+0x2000),4):
            ww=struct.unpack_from("<I",IMG,k)[0]
            if (ww & 0x0F7F0000) in (0x051F0000,0x059F0000):
                pc=BASE+k+8
                imm=(ww & 0xFFF) if (ww & 0x00800000) else -(ww & 0xFFF)
                if pc+imm==BASE+o:
                    a=BASE+k
                    print("   0x%08X (%s) -> 字面量@0x%08X = 0x%08X  函数入口~0x%08X"%(a,WANT[w],BASE+o,w,fnstart(a) or 0))
print("")
print("=== 0x026CA780 (写数据寄存器) 与 0x026CA4FC (读数据寄存器) 的静态事实 ===")
for a in (0x026CA780,0x026CA4FC):
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+0x10]),a):
        print("   0x%08X  %-7s %s"%(i.address,i.mnemonic,i.op_str))
print("")
print("=== 0x02518864 (chan_reset) 全文 ===")
for i in md.disasm(bytes(IMG[0x02518864-BASE:0x025188D0-BASE]),0x02518864):
    print("   0x%08X  %-7s %s"%(i.address,i.mnemonic,i.op_str))
