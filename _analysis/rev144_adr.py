
"""搜 PC 相对算地址（add/sub rX,pc,#imm）指向类注册表区的代码。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
hits=[]
for a in range(BASE, BASE+N-4, 4):
    w=u32(a)
    # ADD Rd, PC, #imm   : cond 0010 1000 1111 Rd imm12  (E28F)
    # SUB Rd, PC, #imm   : E24F
    top=(w>>16)&0xFFFF
    if top in (0xE28F, 0xE24F):
        imm=w & 0xFFF
        rd=(w>>12)&0xF
        pc=a+8
        val=(pc+imm) if top==0xE28F else (pc-imm)
        if 0x020D0300 <= val < 0x020D5000:
            hits.append((a,val,rd))
print("PC 相对指向 0x020D0300-0x020D5000 的指令: %d 条"%len(hits))
for a,v,rd in hits[:20]:
    print("   0x%08X -> 0x%08X (r%d)"%(a,v,rd))
print("")
# 同时看 0x020D1000-0x020D3000（类名/表头）
hits2=[]
for a in range(BASE, BASE+N-4, 4):
    w=u32(a); top=(w>>16)&0xFFFF
    if top in (0xE28F,0xE24F):
        imm=w&0xFFF; pc=a+8
        val=(pc+imm) if top==0xE28F else (pc-imm)
        if 0x020D1000 <= val < 0x020D3000:
            hits2.append((a,val))
print("PC 相对指向 0x020D1000-0x020D3000（类名区/表头）的指令: %d 条"%len(hits2))
for a,v in hits2[:12]:
    print("   0x%08X -> 0x%08X"%(a,v))
