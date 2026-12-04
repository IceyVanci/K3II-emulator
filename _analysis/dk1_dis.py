
"""dk1: CMatrixSwitchService / CSwitchService 代码区线性反汇编 + 常量表转储。

只读 _analysis/p0_image.bin，不修改任何文件（除本脚本自己的输出）。
镜像基址 0x02000000，偏移 = 地址 - 0x02000000。
输出：_analysis/dk1_switch.dis.txt（全文）、控制台（摘要）
"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "p0_image.bin")
data = open(IMG, "rb").read()

def rd32(addr):
    o = addr - BASE
    if 0 <= o <= len(data) - 4:
        return struct.unpack_from("<I", data, o)[0]
    return None

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True

def disasm(start, end):
    """线性反汇编，遇到 capstone 解不出的字就跳 4 字节继续。"""
    out = []
    addr = start
    while addr < end:
        any_ok = False
        for ins in md.disasm(data[addr - BASE: addr - BASE + 4], addr):
            out.append((addr, ins.mnemonic, ins.op_str))
            any_ok = True
        if not any_ok:
            out.append((addr, ".word", "0x%08X" % (rd32(addr) or 0)))
        addr += 4
    return out

# ---- 1. 交换机服务代码区 ----
start, end = 0x0209BB00, 0x0209E400
lines = disasm(start, end)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dk1_switch.dis.txt"), "w", encoding="utf-8") as f:
    for a, m, o in lines:
        f.write("%08X  %-8s %s\n" % (a, m, o))
print("disasm lines:", len(lines))

# ---- 2. 该区所有 PC 相对字面量引用 -> 指向什么 ----
lits = {}
for a, m, o in lines:
    if m == "ldr" and "[pc," in o:
        # 形如 r0, [pc, #0x304]
        i = o.find("#")
        try:
            imm = int(o[i+1:].rstrip("]"), 0)
        except Exception:
            continue
        tgt = a + 8 + imm          # ARM: PC 读的是 addr+8
        v = rd32(tgt)
        lits.setdefault(tgt, []).append(a)
print("pc-relative literal slots:", len(lits))
print()
print("=== 字面量槽（按地址）===")
for tgt in sorted(lits):
    v = rd32(tgt)
    kind = ""
    if v is not None and BASE <= v < BASE + len(data):
        raw = data[v - BASE: v - BASE + 48]
        txt = raw.split(b"\x00")[0]
        if txt and all(32 <= c < 127 or c in (9, 10, 13) for c in txt) and len(txt) >= 3:
            kind = "STR  %r" % (txt[:60],)
        else:
            words = [rd32(v + 4*k) for k in range(6)]
            kind = "DATA " + " ".join("%08X" % (w or 0) for w in words)
    print("%08X  = %s  <- %s   %s" % (tgt, ("%08X" % v) if v is not None else "????????", ",".join("%08X" % x for x in lits[tgt]), kind))

# ---- 3. 开关号表 0x020BE3F0 ----
print()
print("=== 表 0x020BE3F0（8 字节/项）===")
for i in range(60):
    a = 0x020BE3F0 + 8*i
    w0, w1 = rd32(a), rd32(a+4)
    print("id %02X  @%08X  group=%02X mask=%02X   (raw %08X %08X)" % (i, a, w0 or 0, w1 or 0, w0 or 0, w1 or 0))
