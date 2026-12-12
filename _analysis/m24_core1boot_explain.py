# -*- coding: utf-8 -*-
import json, sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
IMG = os.path.join(HERE, "p0_image.bin")
data = open(IMG, "rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

d = json.load(open(os.path.join(HERE, "m24_core1boot_run.json"), encoding="utf-8"))
c = d["core2"]
def hx(v): return "0x%08X" % v if isinstance(v, int) else v
print("== core2 关键字段（紧凑）==")
for k in ("ins","stop","final_pc","final_cpsr","svc","skips","unmapped_page_fills","spin_iters_total","elapsed_s"):
    print("  %-20s %s" % (k, c.get(k)))
print("  own_writes_to_handoff ->", c["own_writes_to_handoff"])
print("  delivered ->", c["delivered"])
print("  control ->", {k: c["control"][k] for k in ("ins","spin_iters","pc","stuck_in_spin","values_seen")})
snap = c["snap"]
print("  snap:")
for k, v in snap.items():
    if k == "spin_values":
        print("     %-22s (%d 项) 首=%s 末=%s" % (k, len(v), v[0], v[-1]))
    else:
        print("     %-22s %s" % (k, v))
print("  拷贝校验:", c["copy_verified"])
print("  last_pcs:", [hx(x) for x in c["last_pcs"]])
print("  top hot:", c["hot"][:6])
print("  pages:", c["pages"][:8])
print()
v = d["variant_1176"]
print("== 变体 1176 紧凑 ==")
for k in ("midr","ins","final_pc","skips","intr","stop","err","regions","delivered"):
    print("  %-12s %s" % (k, v.get(k)))
print("  bne_operands:", v["snap"].get("bne_operands"), " core1_entry:", v["snap"].get("core1_entry"))
print("  拷贝校验:", v["copy_verified"])
print()

def dis(lo, hi, title):
    print("### %s 0x%08X..0x%08X" % (title, lo, hi))
    off = lo - BASE
    for i in md.disasm(data[off:off+(hi-lo)], lo):
        print("  0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()

def words(addr, n):
    off = addr - BASE
    return [int.from_bytes(data[off+i*4:off+i*4+4], "little") for i in range(n)]

dis(0x02021504, 0x02021570, "0x02021504 初始化表遍历器（copy 后的第一跳）")
print("表头 [0x02021538..0x02021544] =", ["0x%08X" % w for w in words(0x02021538, 3)])
print("  推算：sl = 0x%08X + 0x%08X = 0x%08X ; fp = 0x%08X + 0x%08X = 0x%08X ; 条目数 = %d" % (
    0x02021538, words(0x02021538,1)[0], 0x02021538 + words(0x02021538,1)[0],
    0x02021538, words(0x0202153C,1)[0], 0x02021538 + words(0x0202153C,1)[0],
    ((words(0x0202153C,1)[0] - words(0x02021538,1)[0]) // 16)))
print()
dis(0x02027100, 0x02027130, "post-copy 第二热循环 0x02027108")
dis(0x020B4CD0, 0x020B4D10, "0x020B4CD0（0x02021018 bl 的目标；SVC 分派器 0x020B4EC4 同页）")
dis(0x02093AB0, 0x02093AF0, "主跑停止处 pc=0x02093ADC")
dis(0x020214F0, 0x02021508, "0x020214FC 附近（含拷贝池 0x020214F4/F8）")
print("literal 池（复位路径）:")
for a, n in ((0x02000448, 1), (0x0200044C, 1), (0x02000450, 1), (0x02000454, 1), (0x02000458, 1), (0x0200045C, 1),
             (0x02000420+0x28, 1), (0x02000428+0xc8, 1), (0x02000434+0xc0, 1)):
    print("  [0x%08X] = 0x%08X" % (a, words(a,1)[0]))
print()
print("core1 侧池:")
for a in (0x0202010C+0xF1C, 0x02020114+0xF18, 0x02020258+0xE50, 0x02020270+0xE3C,
          0x02020288+0xDA0, 0x02020290+0xD9C, 0x02020FF8+0x4F4, 0x02020FFC+0x4F4,
          0x02020230, 0x0202023C, 0x02020244, 0x0202024C, 0x02020254):
    print("  [0x%08X] = 0x%08X" % (a, words(a,1)[0]))
