
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
def fnstart(a):
    o=a-BASE
    for k in range(o, max(0,o-0x600), -4):
        w=struct.unpack_from("<I",IMG,k)[0]
        if (w & 0xFFFF4000)==0xE92D4000: return BASE+k
        if (w & 0xFFFF8000)==0xE92D8000: return BASE+k
    return None
WANT=[0x30080000,0x30080010,0x30080011,0x30080013,0x30080014,0x30080054,0x3008005D,0x30080050]
# 1) ldr literal refs
print("=== 引用 USIO 字面量的指令（ldr rt,[pc,#imm]）===")
refs={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F7F0000)==0x051F0000 or (w & 0x0F7F0000)==0x059F0000:
        pc=BASE+o+8
        imm=(w & 0xFFF) if (w & 0x00800000) else -(w & 0xFFF)
        tgt=pc+imm
        v=u32(tgt)
        if v in WANT:
            refs.setdefault(v,[]).append((BASE+o, fnstart(BASE+o)))
for v in WANT:
    l=refs.get(v,[])
    print("  0x%08X 被 %d 处引用"%(v,len(l)))
    for a,fs in l[:20]:
        print("     at 0x%08X  函数入口~0x%08X"%(a, fs or 0))
# 2) movw/movt pairs
print("")
print("=== movw 立即数 (低16位 == 0x8000/0x8010/0x8014/0x8054) ===")
MW={0x8000:0x30080000,0x8010:0x30080010,0x8014:0x30080014,0x8054:0x30080054,0x8013:0x30080013,0x805D:0x3008005D}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0xFFF00000)==0xE3000000:   # movw rd,#imm16
        imm=((w>>16)&0xF)<<12 | (w & 0xFFF)
        rd=(w>>12)&0xF
        if imm in MW and rd in (0,1,2,3,4,5,6,7):
            print("   0x%08X movw r%d,#0x%04X  (候选基址 0x%08X)"%(BASE+o,rd,imm,MW[imm]))
# 3) svc 扫描
print("")
print("=== svc 指令在关注区间 ===")
for lo,hi,label in [(0x02518000,0x0251A000,"DPU port 类"),(0x026CA000,0x026CB000,"SSIO 通道驱动"),
                    (0x02743000,0x02744000,"DPU 上层"),(0x0269A400,0x0269AC00,"CDpu 命令包")]:
    hits=[]
    for o in range(lo-BASE,hi-BASE,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w & 0x0F000000)==0x0F000000:
            hits.append((BASE+o,w))
    print("  %s: %d 处 svc %s"%(label,len(hits),[("0x%08X"%a) for a,w in hits[:12]]))
