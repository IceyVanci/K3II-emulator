
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=48):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
def dump(lo,hi,path):
    out=[]
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        out.append("0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
    open(path,"w",encoding="utf-8").write("\n".join(out)+"\n")
    return len(out)
print("dumped", dump(0x02518B10,0x02519240,"_analysis/kr_port2.txt"))
print("dumped", dump(0x02743280,0x02743640,"_analysis/kr_dpudrv.txt"))
print("dumped", dump(0x0269A560,0x0269AB20,"_analysis/kr_dpucom.txt"))
print("")
print("=== 跳转表候选 (ldr pc,[pc,rN,lsl #2]) 与 cmp 链 ===")
RANGES=[(0x02518000,0x0251A400,"DPU port 类"),(0x0269A400,0x0269B000,"CDpu com"),
        (0x02743200,0x02743700,"CDpuDriver 层"),(0x026CA000,0x026CB200,"SSIO 通道驱动")]
for lo,hi,label in RANGES:
    print("--- %s ---"%label)
    for o in range(lo-BASE,hi-BASE,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        a=BASE+o
        # ldr pc,[pc, rX, lsl #2] : cond 1110 0111 1001 1111 ... E79FF000 variant: 0xE79FF100
        if (w & 0x0FFFFF00)==0x079FF100 and (w>>28) in (0,0xE>>0) :
            reg=(w>>8)&0xF
            tbl=a+8+((w>>0)&0xFFF) if False else a+8
            print("  0x%08X  ldr pc,[pc,r%d,lsl #2] (候选表 → 需按 ARM 惯例取 addr+8)"%(a,reg))
        if w==0xE12FFF1E: pass
    # cmp chains: count consecutive cmp/#imm sequences
print("")
print("=== 引用字符串 'DPU ACCESS' / 'DPU Com' 的指令 ===")
for tgt,label in [(0x02518AF6,"@@DPU ACCESS conflicted."),(0x0269AA7C,"DPU Com TIMEOUT"),(0x0269AA90,"?")]:
    print("  %s @0x%08X : '%s'"%(label,tgt,txt(tgt,40)))
