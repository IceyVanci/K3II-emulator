# -*- coding: utf-8 -*-
"""M25-3：0x00100000-0x001027FF 的"引用者"分类 —— 到底有没有代码把它当**写基址**。

三条装载路径都查：
  路径 1  ldr rX,[pc,#imm]（字面量池）里，被取出的字落在目标区间；
  路径 2  movw/movt 组合凑出落在目标区间的值；
  路径 3  mov rX,#imm 直接给（ARM 立即数可编码 0x00100000）。
对每个站点看**紧随的 5 条指令**，判该寄存器被当：写基址 / 读基址 / 地址算术后再作基址 /
CP15 配置 / SP 建立 / 其它（含未使用、被覆盖）。
目标区间主判 [0x00100000,0x00102800)；[0x00102800,0x00110000) 只作对照。
只读镜像；不写 k3ii/。
"""
import sys, os
import array, struct
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
LEN = len(img)
NW = LEN // 4
arr = array.array("I")
arr.frombytes(img[:NW * 4])
if sys.byteorder != "little":
    arr.byteswap()

from capstone import (Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_MEM, CS_OP_REG, CS_OP_IMM)
from capstone.arm import ARM_OP_MEM, ARM_OP_REG, ARM_OP_IMM

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True

LO, HI = 0x00100000, 0x00102800           # 主判目标区间
CTX_LO, CTX_HI = 0x00102800, 0x00110000    # 对照区间（system sp=0x00102800 起）

WRITE_PRE = ("str", "stm", "push", "swp", "strex", "stlex")
READ_PRE = ("ldr", "ldm", "pop", "ldre", "ldrd", "ldrex")
MEM_BASE_IS_FIRST = ("ldm", "stm", "push", "pop")


def u32(a):
    i = (a - BASE) >> 2
    return arr[i] if 0 <= i < NW else 0


def dec(a, n=1):
    off = a - BASE
    if off < 0 or off + n * 4 > LEN:
        return []
    return list(md.disasm(img[off: off + n * 4], a))


def mem_base(ins):
    """返回内存操作数的基址寄存器名；寄存器列表型（ldm/stm/push/pop）取第一个 REG 操作数。"""
    for op in ins.operands:
        if op.type == ARM_OP_MEM:
            return ins.reg_name(op.mem.base)
    m = ins.mnemonic
    if any(m.startswith(p) and m != "ldr" and m != "str" for p in MEM_BASE_IS_FIRST):
        for op in ins.operands:
            if op.type == ARM_OP_REG:
                return ins.reg_name(op.reg)
    return None


def mem_disp(ins):
    for op in ins.operands:
        if op.type == ARM_OP_MEM:
            return op.mem.disp
    return 0


def is_write(ins):
    return any(ins.mnemonic.startswith(p) for p in WRITE_PRE)


def is_read(ins):
    return any(ins.mnemonic.startswith(p) for p in READ_PRE)


def dest_reg(ins):
    if not ins.operands:
        return None
    op = ins.operands[0]
    if op.type == ARM_OP_REG and op.access & 2:
        return ins.reg_name(op.reg)
    return None


def is_term(ins):
    """控制流终止符：窗口不能越过它（否则会把"下一个函数"的代码算进来）。"""
    m, o = ins.mnemonic, ins.op_str
    if m in ("bx", "blx", "b", "b.w"):
        return True
    if (m.startswith("pop") or m.startswith("ldm")) and "pc" in o:
        return True
    if m.startswith("mov") and ("pc" in o or m == "movs"):
        return "pc" in o
    if m.startswith("subs") and "pc" in o:
        return True
    return False


def classify(site, reg, val):
    """看站点后 5 条，返回 (类别, 证据列表)。"""
    if reg == "sp":
        return "SP_SETUP", ["站点自身把值装进 sp"]
    nxt = []
    a = site + 4
    for _ in range(5):
        got = dec(a, 1)
        if not got:
            break
        nxt.append(got[0])
        a += 4
        if is_term(got[0]):
            break
    ev = ["0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str) for i in nxt]
    derived = set()
    saw_arith = False
    for ins in nxt:
        b = mem_base(ins)
        if b == reg:
            if is_write(ins):
                return "WRITE_BASE", ev
            if is_read(ins):
                return "READ_BASE", ev
        if b is not None and b in derived:
            if is_write(ins):
                return "WRITE_BASE(DERIVED)", ev
            if is_read(ins):
                return "READ_BASE(DERIVED)", ev
        if ins.mnemonic in ("add", "sub", "addw", "subw", "adds", "subs"):
            srcs = [ins.reg_name(o.reg) for o in ins.operands if o.type == ARM_OP_REG]
            d = dest_reg(ins)
            if reg in srcs and d and d != reg:
                saw_arith = True
                derived.add(d)
            elif reg in srcs and d == reg:
                return "SELF_ARITH", ev
        if ins.mnemonic in ("mcr", "mrc"):
            return "CP15_CONFIG", ev
        if ins.mnemonic in ("bl", "blx", "bx"):
            # 值可能在 5 条之外被当参数用；这里只能报"传出去了"，不能断言未使用
            return "CALL_OUT", ev
        if ins.mnemonic in ("mov", "movs") and dest_reg(ins) == reg and reg != "sp":
            pass
        # 该寄存器被后面某条指令覆盖 -> 本次值没被当基址用
        d = dest_reg(ins)
        if d == reg and ins.mnemonic not in ("add", "sub", "addw", "subw", "orr", "and", "bic", "eor"):
            return ("ADDR_ARITH_ONLY" if saw_arith else "OVERWRITTEN"), ev
    if saw_arith:
        return "ADDR_ARITH_ONLY", ev
    return "OTHER", ev


# ---------------- 路径 1：ldr rX,[pc,#imm] ----------------
print("=" * 88)
print("1. 路径 1：ldr rX,[pc,#imm] 取出的字面量落在 [0x00100000,0x00102800)")
print("=" * 88)
sites = []
for i in range(NW):
    w = arr[i]
    if (w >> 28) == 0xF:
        continue
    if (w & 0x0F7F0000) != 0x051F0000:      # LDR 立即数偏移、P=1、B=0、W=0、L=1、Rn=pc
        continue
    addr = BASE + i * 4
    got = dec(addr, 1)
    if not got:
        continue
    ins = got[0]
    # 用 detail 校正：必须是 ldr rX,[pc,#±imm]
    mb = mem_base(ins)
    if mb != "pc" or not ins.mnemonic.startswith("ldr"):
        continue
    U = 1 if (w & 0x00800000) else 0
    imm = w & 0xFFF
    lit = (addr + 8 + imm) if U else (addr + 8 - imm)
    if not (BASE <= lit < BASE + LEN):
        continue
    val = u32(lit) if (lit & 3) == 0 else 0
    if LO <= val < HI:
        reg = ins.reg_name(ins.operands[0].reg)
        sites.append((addr, reg, val, lit, ins.op_str))
def code_ctx(site, n=3):
    """站点前 n 个字能否连续解码（用来区分"真代码"和"数据里碰巧match编码的字"）。"""
    a = site - (n - 1) * 4
    got = dec(a, n)
    return len(got) == n and got[-1].address == site


print("  命中站点数 = %d（路径 1）" % len(sites))
print("  其中有代码上下文（站点前 2 个字能连续解码到站点）= %d / %d"
      % (sum(1 for s in sites if code_ctx(s[0])), len(sites)))
cnt = Counter(); ex = defaultdict(list)
kinds = {}
for addr, reg, val, lit, txt in sites:
    k, ev = classify(addr, reg, val)
    kinds[addr] = (k, reg, val, code_ctx(addr))
    cnt[k] += 1
    if len(ex[k]) < 3:
        ex[k].append((addr, reg, val, lit, txt, ev))
print("  分类计数：%s" % dict(cnt))
for k in sorted(cnt):
    print()
    print("  [%s] %d 处，例：" % (k, cnt[k]))
    for addr, reg, val, lit, txt, ev in ex[k]:
        print("     ldr@0x%08X  %s（%s）  <- 字面量 [0x%08X] = 0x%08X" % (addr, reg, txt, lit, val))
        for e in ev:
            print("          %s" % e)

# ---------------- 路径 2/3：movw/movt、mov #imm ----------------
print()
print("=" * 88)
print("2. 路径 2/3：movw/movt 组合、mov rX,#imm 直接凑出目标区间")
print("=" * 88)
movw = {}
movt = {}
movimm = []
for i in range(NW):
    w = arr[i]
    if (w >> 28) == 0xF:
        continue
    addr = BASE + i * 4
    if (w & 0x0FF00000) == 0x03000000:                 # MOVW
        rd = (w >> 12) & 0xF
        imm16 = (((w >> 16) & 0xF) << 12) | (w & 0xFFF)
        movw.setdefault(rd, []).append((addr, imm16))
    elif (w & 0x0FF00000) == 0x03400000:                # MOVT
        rd = (w >> 12) & 0xF
        imm16 = (((w >> 16) & 0xF) << 12) | (w & 0xFFF)
        movt.setdefault(rd, []).append((addr, imm16))
    elif (w & 0x0FE00000) == 0x03A00000:                # MOV imm
        imm12 = w & 0xFFF
        rot = ((imm12 >> 8) & 0xF) * 2
        v = ((imm12 & 0xFF) >> rot) | ((imm12 & 0xFF) << (32 - rot)) if rot else (imm12 & 0xFF)
        v &= 0xFFFFFFFF
        if LO <= v < HI:
            movimm.append((addr, (w >> 12) & 0xF, v))
print("  movw 指令 %d 条 / movt 指令 %d 条 / mov #imm 且值在目标区间的 %d 条"
      % (sum(len(v) for v in movw.values()), sum(len(v) for v in movt.values()), len(movimm)))
mt_pairs = []
for rd in sorted(set(movw) & set(movt)):
    for aw, lo16 in movw[rd]:
        for at, hi16 in movt[rd]:
            if at <= aw or at - aw > 0x40:
                continue
            v = (hi16 << 16) | lo16
            if LO <= v < HI:
                mt_pairs.append((aw, at, rd, v))
print("  movw/movt 组合出的目标区间值 = %d 处" % len(mt_pairs))
for aw, at, rd, v in mt_pairs[:10]:
    print("     0x%08X/0x%08X r%d = 0x%08X" % (aw, at, rd, v))
mcnt = Counter(); mex = defaultdict(list)
for addr, rd, v in movimm:
    reg = "r%d" % rd
    k, ev = classify(addr, reg, v)
    ctx = code_ctx(addr)
    k = k + ("" if ctx else "(无代码上下文)")
    mcnt[k] += 1
    if len(mex[k]) < 3:
        mex[k].append((addr, reg, v, ev))
print("  mov #imm 命中 %d 处，分类计数：%s" % (len(movimm), dict(mcnt)))
for k in sorted(mcnt):
    print("   [%s] %d 处" % (k, mcnt[k]))
    for addr, reg, v, ev in mex[k]:
        print("     mov@0x%08X  %s = 0x%08X" % (addr, reg, v))
        for e in ev:
            print("           %s" % e)

# ---- TCM 区域寄存器（CP15 c9,c1,0/1）的所有写入点：谁在配置 ITCM 基址 ----
print()
print("  附：全镜像里写 ITCM/DTCM 区域寄存器（mcr p15,0,rX,c9,c1,0 / c9,c1,1）的站点")
# 宽扫：任意 op1/op2/CRm、只要 cond=1110 + coproc=15 + CRn=9 + bit4=1，再用 capstone 复核
wide = []
for i in range(NW):
    w = arr[i]
    if (w & 0xFF0F0F10) == 0xEE090F10:
        a = BASE + i * 4
        got = dec(a, 1)
        if got and got[0].mnemonic in ("mcr", "mrc") and "p15" in got[0].op_str and "c9" in got[0].op_str:
            wide.append((a, got[0].mnemonic, got[0].op_str))
print("  宽扫（op1/op2/CRm 全放开 + capstone 复核）共 %d 处：" % len(wide))
for a, m, o in wide:
    print("     0x%08X  %-4s %s" % (a, m, o))
for pat, tag in ((0xEE000F11, "ITCM c9,c1,0 (mcr)"), (0xEE000F31, "DTCM c9,c1,1 (mcr)"),
                 (0xEE100F11, "ITCM c9,c1,0 (mrc 读)"), (0xEE100F31, "DTCM c9,c1,1 (mrc 读)")):
    hits = [BASE + i * 4 for i in range(NW) if (arr[i] & 0xFFF0FFFF) == pat]
    print("     %s : %d 处 %s" % (tag, len(hits), ["0x%08X" % h for h in hits]))
    for h in hits[:4]:
        print("       ---- 0x%08X 前 8 条 ----" % h)
        lo = h - 7 * 4
        for ins in dec(lo, 8):
            print("          0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))

# ---------------- 路径 4：字面量池普查 ----------------
print()
print("=" * 88)
print("3. 字面量池普查：镜像里值落在目标区间的**字**有多少个、其中多少个真被 ldr 引用")
print("=" * 88)
valwords = [(BASE + i * 4, arr[i]) for i in range(NW) if LO <= arr[i] < HI]
print("  值在目标区间的 32 位字 = %d 个" % len(valwords))
refd = set(lit for _a, _r, _v, lit, _t in sites)
print("  其中被 ldr 站点引用的字面量 = %d 个" % len(set(a for a, v in valwords if a in refd)))
print("  ldr 站点引用的字面量地址（去重，前 20）：")
for a in sorted(refd)[:20]:
    print("     [0x%08X] = 0x%08X" % (a, u32(a)))
print("  按值统计（值 -> 出现次数，前 12）：")
for v, c in Counter(v for _a, v in valwords).most_common(12):
    print("     0x%08X : %d 次" % (v, c))
print("  对照：值落在 [0x00102800,0x00110000) 的字 = %d 个"
      % sum(1 for i in range(NW) if CTX_LO <= arr[i] < CTX_HI))

# ---------------- 汇总 ----------------
print()
print("=" * 88)
print("4. 汇总：镜像里有没有代码把 0x00100000-0x001027FF 当写基址？")
print("=" * 88)
wr = sum(c for k, c in cnt.items() if k.startswith("WRITE_BASE"))
cc = Counter(k for a, r, v, _l, _t in sites for k in [kinds[a][1] if False else kinds[a][0]] if kinds[a][3])
print("  只看「有代码上下文」的站点：%d / %d，其分类计数：%s"
      % (sum(cc.values()), len(sites), dict(cc)))
print("  路径 1 站点总数 = %d" % len(sites))
print("  其中 WRITE_BASE / WRITE_BASE(DERIVED) = %d 处" % wr)
print("  READ_BASE / READ_BASE(DERIVED) = %d 处"
      % sum(c for k, c in cnt.items() if k.startswith("READ_BASE")))
print("  CP15_CONFIG = %d 处 / SP_SETUP = %d 处 / ADDR_ARITH_ONLY = %d 处 / OTHER = %d 处 / OVERWRITTEN = %d 处"
      % (cnt.get("CP15_CONFIG", 0), cnt.get("SP_SETUP", 0), cnt.get("ADDR_ARITH_ONLY", 0),
         cnt.get("OTHER", 0), cnt.get("OVERWRITTEN", 0)))
print("  movw/movt / mov#imm 路径命中 = %d / %d 处（写基址 0 处）"
      % (len(mt_pairs), len(movimm)))
import json
json.dump([{"pc": a, "reg": r, "val": v, "kind": kinds[a][0], "code_ctx": kinds[a][3]}
           for a, r, v, _l, _t in sites],
          open(os.path.join(HERE, "m25_loader_lits.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("  站点清单已写入 _analysis/m25_loader_lits.json（%d 条，供 m25_loader_writes.py 做"
      "「静态站点 x 动态执行」交叉验证）" % len(sites))
print()
print("  把每处 WRITE_BASE 的**有效地址**算出来（val + 位移），看有没有落进目标区间：")
for addr, reg, val, lit, txt in sites:
    k, ev = classify(addr, reg, val)
    if not k.startswith("WRITE_BASE"):
        continue
    print("     站点 0x%08X %s=0x%08X -> %s" % (addr, reg, val, ev[-1] if ev else ""))
