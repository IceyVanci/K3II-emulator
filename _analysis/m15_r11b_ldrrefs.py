
# -*- coding: utf-8 -*-
"""m15_r11b —— 修正编码掩码：找引用服务号字面量的 ldr（0xE59F_Rd_imm12）。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
def word(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
LITS={0x027B15F8:"0x80700100", 0x020C397C:"0x80340200", 0x027B1634:"0x80340200",
      0x027B1660:"0x80360500", 0x027DB36C:"0x80580100"}
refs=collections.defaultdict(list)
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=word(a)
    if (w & 0xFFFF0000)==0xE59F0000:          # ldr rX,[pc,#imm12]
        tgt=a+8+(w & 0xFFF)
        if tgt in LITS: refs[tgt].append((a,(w>>12)&0xF))
for la,name in LITS.items():
    rs=refs.get(la,[])
    print("字面量 0x%08X (%s) 被 %d 条 ldr 引用：%s" % (la,name,len(rs),
          " ".join("0x%08X->r%d"%(a,rd) for a,rd in rs[:8])))
