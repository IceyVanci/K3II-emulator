
"""s3_waitidle3.py —— 用「回跳型 bne」枚举 0x026C391C 里全部等待循环（两种模板都覆盖）。"""
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000; IMG=open("_analysis/p0_image.bin","rb").read()
MD=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dec(a,n):
    o=a-BASE; return list(MD.disasm(IMG[o:o+4*n],a))
def imm(s):
    try: return int(s.split("#")[-1].strip().rstrip("]").rstrip(",").strip(),0)
    except Exception: return None
ins = dec(0x026C391C, 0x900//4)
# 找函数真正的结束：第一个 pop{...,pc} / bx lr（跳过内联的叶子谓词？它们都在别的地址）
end=None; depth=0
for i in ins:
    if i.mnemonic.startswith("pop") and "pc" in i.op_str: end=i.address; break
    if i.mnemonic=="bx" and i.op_str=="lr": end=i.address; break
print("函数体线性终点 = %08X（若为 %08X 则整函数就这么长）" % (end or 0, 0x026C391C))
loops=[]
for i in ins:
    if i.mnemonic in ("bne","bne.w","bgt") and "#" in i.op_str:
        t=imm(i.op_str)
        if t is not None and t < i.address:
            loops.append((t, i.address, i.mnemonic))
print("\n=== 回跳型等待循环 = %d 个 ===" % len(loops))
print("序 循环首    判定指令  块内 ldr 对象偏移   谓词(s)                掩码")
for n,(head,bne,mn) in enumerate(loops,1):
    seg=[i for i in ins if head<=i.address<=bne]
    offs=[]; preds=[]; masks=[]
    for k,i in enumerate(seg):
        if i.mnemonic=="ldr" and i.op_str.startswith("r0, [r4") and "#" in i.op_str:
            offs.append(imm(i.op_str))
        if i.mnemonic=="bl" and "#" in i.op_str:
            preds.append(imm(i.op_str))
        if i.mnemonic.startswith("and") and "#" in i.op_str: masks.append(imm(i.op_str))
        if i.mnemonic=="cmp" and "#" in i.op_str: masks.append(("cmp",imm(i.op_str)))
    print("%-3d %08X %08X  %-20s %-22s %s" % (n, head, bne, offs, ["%08X"%p for p in preds], masks))
print("\n尾部（0x026C3BF0 起 32 条）:")
for i in [x for x in ins if x.address>=0x026C3BF0][:32]:
    print("   %08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
json.dump([(h,b,m) for h,b,m in loops], open("_analysis/s3_loops.json","w"))
