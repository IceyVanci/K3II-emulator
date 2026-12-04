
"""s3_waitidle2.py —— 沿 b 链展开 0x026C391C 的全部等待块，并完整反汇编 4 个忙谓词。"""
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
bl = json.load(open("_analysis/s3_waitidle_blocks.json"))
# 继续往后扫，直到链结束
cur = bl[-1]["next"]
extra=[]
seen=set(b["head"] for b in bl)
while cur and cur not in seen and len(extra)<80:
    ins = dec(cur, 14)
    if not (ins[0].mnemonic=="mov" and ins[0].op_str=="r0, #1") or imm(ins[1].op_str)!=0x0270BF34:
        print("链在 %08X 断开；该处指令：" % cur)
        for i in dec(cur,6): print("   %08X %-7s %s"%(i.address,i.mnemonic,i.op_str))
        break
    b={"head":cur,"obj_off":None,"pred":None,"bne":None,"next":None}
    for j in range(2,12):
        i=ins[j]
        if i.mnemonic=="ldr" and i.op_str.startswith("r0, [r4"): b["obj_off"]=imm(i.op_str)
        elif i.mnemonic=="bl" and b["pred"] is None: b["pred"]=imm(i.op_str)
        elif i.mnemonic=="bne":
            b["bne"]=imm(i.op_str)
            for k in range(j+1,16):
                if ins[k].mnemonic=="b": b["next"]=imm(ins[k].op_str); break
                if ins[k].mnemonic.startswith("pop") and "pc" in ins[k].op_str: break
                if ins[k].mnemonic=="bx": break
            break
    extra.append(b); seen.add(cur); cur=b["next"]
    if b["next"] is None: print("链在块 %08X 结束（无后继 b）"%b["head"])
allb = bl + extra
print("=== 全部等待块 = %d ===" % len(allb))
for n,b in enumerate(allb,1):
    print("%-3d %08X  obj+%-6s pred=%s" % (n,b["head"], ("%#x"%b["obj_off"]) if b["obj_off"] is not None else "?",
          ("%08X"%b["pred"]) if b["pred"] else "?"))
print("\n不同谓词入口:", sorted(set(b["pred"] for b in allb if b["pred"])))
print("\n=== 谓词函数完整反汇编 ===")
for p in sorted(set(b["pred"] for b in allb if b["pred"])):
    print("\n-- %08X --" % p)
    for i in dec(p,12):
        print("   %08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
        if i.mnemonic=="bx" or (i.mnemonic.startswith("pop") and "pc" in i.op_str): break
print("\n对象偏移去重（共 %d 个）:" % len(set(b["obj_off"] for b in allb if b["obj_off"] is not None)),
      sorted(set(b["obj_off"] for b in allb if b["obj_off"] is not None)))
json.dump(allb, open("_analysis/s3_waitidle_blocks.json","w"), indent=1)
