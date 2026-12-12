# -*- coding: utf-8 -*-
"""P1 续：谁在**写** 0x00380000-0x00400000 那块内存？（静态）

做法：全镜像扫 ARM 的 `ldr rX,[pc,#imm]`，算出它取的**字面量所在地址**；
如果那个字面量的**值**落在 0x00380000-0x00400000，就说明有代码拿到了这个区的指针；
再看紧随其后的 6 条指令里有没有 `str/strb/strh` 用它 —— 有就是**写者**，只有 ldr 就是读者。

这是"给第二核补的数据从哪来"的直接线索：如果写者在 A9 的启动代码里，我们就可以在宿主上跑它；
如果写在第二核自己的代码里，那说明它会自己初始化（我们的模型应该也能走到）。
用法：py _analysis/m24_who_writes_0038.py
"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
LO, HI = 0x00380000, 0x00400000

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def lit_of_pc_ldr(addr, op_str):
    "把 'ldr rX, [pc, #imm]' 解析成字面量地址；不是这种形式就返回 None。"
    s = op_str.replace(" ", "")
    if "[pc," not in s:
        return None
    try:
        imm = s.split("[pc,")[1].rstrip("]")
        if not imm.startswith("#"):
            return None
        v = int(imm[1:], 0)
    except Exception:
        return None
    return addr + 8 + v

writers, readers = [], []
count = 0
for off in range(0, len(IMG) - 3, 4):
    addr = BASE + off
    w = struct.unpack_from("<I", IMG, off)[0]
    if (w >> 28) == 0xF:
        continue
    if (w & 0x0F7F0000) != 0x051F0000:      # ldr rX,[pc,#imm] 的编码族
        continue
    ins = next(md.disasm(IMG[off:off + 4], addr), None)
    if ins is None:
        continue
    la = lit_of_pc_ldr(addr, ins.op_str)
    if la is None or not (BASE <= la < BASE + len(IMG)):
        continue
    val = struct.unpack_from("<I", IMG, la - BASE)[0]
    if not (LO <= val < HI and (val & 3) == 0):
        continue
    count += 1
    # 看后面 8 条里有没有 store 用到同一个寄存器
    reg = ins.op_str.split(",")[0].strip()
    nxt = list(md.disasm(IMG[off + 4: off + 4 + 32], addr + 4))[:8]
    uses = [("0x%08X %s %s" % (i.address, i.mnemonic, i.op_str)) for i in nxt
            if i.mnemonic.startswith("str") and reg in i.op_str]
    (writers if uses else readers).append({"pc": addr, "reg": reg,
                                           "literal": la, "value": val, "uses": uses})

print("取值落在 0x00380000-0x00400000 的 ldr 站点：%d" % count)
print("其中后面出现 store（写者候选）：%d" % len(writers))
for w in writers[:15]:
    print("   pc=0x%08X  %s <- 0x%08X（字面量 0x%08X）" % (w["pc"], w["reg"], w["value"], w["literal"]))
    for u in w["uses"][:2]:
        print("        %s" % u)
print("只读站点（前 15）：%d 个" % len(readers))
for r in readers[:15]:
    print("   pc=0x%08X  %s <- 0x%08X" % (r["pc"], r["reg"], r["value"]))
