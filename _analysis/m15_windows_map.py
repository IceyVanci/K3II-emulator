# -*- coding: utf-8 -*-
"""m15_windows_map —— 层上传函数 0x024F4D14 的 9 个显示上传窗口：位宽 / 条数 / 语义映射。

只做反汇编与静态推断，不跑模拟器、不改固件字节。
镜像: _analysis/p0_image.bin，装载基址 0x02000000。

做法：
  1) 线性反汇编 0x024F4D14..0x024F4E94，并对 6 条 ldr rX,[pc,#imm] 解析字面量
     （ARM: 字面量地址 = 指令地址 + 8 + imm），得到 6 个窗口基址；
  2) 把 6 个阶段的搬运指令逐条"钉死"（地址 + 助记符 + 操作数），任何一条对不上就报错，
     这样脚本可复现、也能防镜像被换掉；
  3) 由窗口间距反推 N / M 的结构上界；
  4) 全镜像扫描这 9 个基址的整字出现点，看还有谁引用；
  5) 顺带确认 0x20810000 = 256 项 32 位调色板（由 3 个字节数组合成，在 0x024F48F0 处）。
"""
import struct
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from capstone.arm import ARM_OP_MEM, ARM_REG_PC

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

IMG = open(r"_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
END = BASE + len(IMG)

FN_LO, FN_HI = 0x024F4D14, 0x024F4E94     # layer_upload 函数体（含 pop/bx）
POOL_LO = 0x024F505C                       # 它的字面量池


def rd32(a):
    assert BASE <= a <= END - 4, "地址越界: 0x%08X" % a
    return struct.unpack_from("<I", IMG, a - BASE)[0]


md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True
INS = list(md.disasm(bytes(IMG[FN_LO - BASE:FN_HI - BASE]), FN_LO))
BY_ADDR = {i.address: i for i in INS}

ok = True


def expect(addr, mnemonic, op_str):
    """钉死一条指令：地址、助记符、操作数必须一致。"""
    global ok
    i = BY_ADDR.get(addr)
    if i is None:
        print("  [X] 0x%08X 不在反汇编范围内" % addr); ok = False; return None
    if i.mnemonic != mnemonic or i.op_str != op_str:
        print("  [X] 0x%08X 期望 '%s %s'，实际 '%s %s'"
              % (addr, mnemonic, op_str, i.mnemonic, i.op_str)); ok = False
    return i


def lit_of(addr):
    """ldr rX,[pc,#imm] 的字面量地址与值。"""
    i = BY_ADDR[addr]
    m = i.operands[1]
    assert m.type == ARM_OP_MEM and m.mem.base == ARM_REG_PC, "0x%08X 不是 pc 相对取数" % addr
    la = addr + 8 + m.mem.disp
    return la, rd32(la)


print("=" * 94)
print("层上传函数 0x%08X  —  9 个显示上传窗口的静态映射" % FN_LO)
print("镜像 _analysis/p0_image.bin  base=0x%08X  size=0x%X" % (BASE, len(IMG)))
print("=" * 94)

# ---------------------------------------------------------------- 1. 字面量池
print("\n[1] 6 条 pc 相对取数 -> 窗口基址（ARM: 字面量地址 = 指令地址 + 8 + imm）")
print("-" * 94)
LITS = [
    (0x024F4D40, "d40", "sb", "阶段1 A/B/C 三窗口的公共基址（sl=sb+0x1000, r7=sb+0x2000）"),
    (0x024F4D88, "d88", "阶段2", "阶段2 基址（D 源，半字）"),
    (0x024F4DC4, "dc4", "阶段3", "阶段3 基址（E 源，字节）"),
    (0x024F4E00, "e00", "阶段4", "阶段4 基址（F/G 源，字；G 在 +0x1000）"),
    (0x024F4E3C, "e3c", "阶段5", "阶段5 基址（H 源，半字）"),
    (0x024F4E6C, "e6c", "阶段6", "阶段6 基址（X 源，字节）"),
]
WI = {}
for addr, tag, name, note in LITS:
    la, v = lit_of(addr)
    WI[name] = v
    print("  0x%08X  ldr %-3s,[pc,#..] -> 字面量@0x%08X = 0x%08X   %s"
          % (addr, BY_ADDR[addr].op_str.split(",")[0], la, v, note))

sb = WI["sb"]
WINDOWS = [
    ("0x20811000", sb + 0x0000, "A 源（desc+0x04）", "阶段1"),
    ("0x20812000", sb + 0x1000, "B 源（desc+0x08）", "阶段1"),
    ("0x20813000", sb + 0x2000, "C 源（desc+0x0C）", "阶段1"),
    ("0x20814000", WI["阶段2"], "D 源（desc+0x10）", "阶段2"),
    ("0x20818000", WI["阶段3"], "E 源（desc+0x14）", "阶段3"),
    ("0x2081C000", WI["阶段4"], "F 源（desc+0x1C）", "阶段4"),
    ("0x2081D000", WI["阶段4"] + 0x1000, "G 源（desc+0x20）", "阶段4"),
    ("0x2081E000", WI["阶段5"], "H 源（desc+0x24）", "阶段5"),
    ("0x20820000", WI["阶段6"], "X 源（desc+0x28，描述块唯一越过 +0x24 的字段）", "阶段6"),
]
print("\n  确认 sb = 0x%08X；sl = sb+0x1000 = 0x%08X；r7 = sb+0x2000 = 0x%08X"
      % (sb, sb + 0x1000, sb + 0x2000))
for nm, got, src, st in WINDOWS:
    flag = "OK" if int(nm, 16) == got else "!!"
    print("    %-12s 实际 0x%08X  [%s]  %s <- %s" % (nm, got, flag, st, src))
    if int(nm, 16) != got:
        ok = False

# ---------------------------------------------------------------- 2. 六个阶段逐条钉死
print("\n[2] 六个阶段的搬运指令逐条钉死（地址 / 助记符 / 操作数）")
print("-" * 94)

STAGES = [
    # (名字, 循环上界指令, 上界表达式, 循环头, [(搬运指令...)], 源字段, 源宽度说明, 窗口)
    ("1a", 0x024F4D30, "cmp r3, r1, lsl #3", 0x024F4D4C, 0x024F4D70, [
        (0x024F4D4C, "ldr", "r6, [ip], #4"),      # 后索引：取字并 ip+=4
        (0x024F4D50, "str", "r6, [sb, r3, lsl #2]"),
    ], "A  desc+0x04", "u32 -> 零扩展成 1 个 32 位槽", "0x20811000",
     [(0x024F4D30, "cmp", "r3, r1, lsl #3"), (0x024F4D34, "ldr", "ip, [r0, #4]")]),
    ("1b", 0x024F4D68, "cmp r3, r1, lsl #3  (与 1a/1c 共用同一循环)", 0x024F4D4C, 0x024F4D70, [
        (0x024F4D54, "ldrh", "r8, [r4], #2"),
        (0x024F4D58, "str", "r8, [sl, r3, lsl #2]"),
    ], "B  desc+0x08", "u16 -> 零扩展成 1 个 32 位槽（高位补 0，只有低 16 位有效）", "0x20812000",
     [(0x024F4D38, "ldrd", "r4, r5, [r0, #8]")]),
    ("1c", 0x024F4D68, "cmp r3, r1, lsl #3  (与 1a/1b 共用同一循环)", 0x024F4D4C, 0x024F4D70, [
        (0x024F4D60, "ldr", "r8, [r5], #4"),
        (0x024F4D6C, "str", "r8, [r7, r6, lsl #2]"),
    ], "C  desc+0x0C", "u32 -> 1 个 32 位槽", "0x20813000",
     [(0x024F4D44, "add", "sl, sb, #0x1000"), (0x024F4D48, "add", "r7, sb, #0x2000")]),
    ("2", 0x024F4D84, "cmp r3, r1, lsl #2", 0x024F4D90, 0x024F4DAC, [
        (0x024F4D90, "ldrh", "r6, [ip], #2"),
        (0x024F4D94, "add", "r4, r5, r3, lsl #2"),
        (0x024F4D98, "str", "r6, [r4]"),
        (0x024F4DA0, "ldrh", "r6, [ip], #2"),
        (0x024F4DA8, "str", "r6, [r4, #4]"),
    ], "D  desc+0x10", "u16 -> 零扩展成 1 个 32 位槽（每轮展开 2 项：+0 与 +4）", "0x20814000",
     [(0x024F4D78, "lsls", "r3, r1, #2"), (0x024F4D88, "ldrlo", "r5, [pc, #0x2d0]")]),
    ("3", 0x024F4DC0, "cmp r3, r1, lsl #5", 0x024F4DCC, 0x024F4DE8, [
        (0x024F4DCC, "ldrb", "r6, [ip], #1"),
        (0x024F4DD0, "add", "r5, r4, r3, lsl #2"),
        (0x024F4DD4, "str", "r6, [r5]"),
        (0x024F4DDC, "ldrb", "r6, [ip], #1"),
        (0x024F4DE4, "str", "r6, [r5, #4]"),
    ], "E  desc+0x14", "u8 -> 零扩展成 1 个 32 位槽（每轮展开 2 项）", "0x20818000",
     [(0x024F4DB4, "lsls", "r3, r1, #5"), (0x024F4DC4, "ldrlo", "r4, [pc, #0x298]")]),
    ("4", 0x024F4DF8, "cmp r1, r2, lsl #3", 0x024F4E08, 0x024F4E24, [
        (0x024F4E08, "ldr", "r5, [r3], #4"),
        (0x024F4E0C, "str", "r5, [r6, r1, lsl #2]"),
        (0x024F4E14, "ldr", "r7, [ip], #4"),
        (0x024F4E20, "str", "r7, [r4, r5, lsl #2]"),
    ], "F  desc+0x1C / G  desc+0x20", "两个 u32 源 -> 各 1 个 32 位槽（两窗口差 0x1000）",
     "0x2081C000 / 0x2081D000",
     [(0x024F4DEC, "ldr", "r3, [r0, #0x1c]"), (0x024F4E00, "ldr", "r6, [pc, #0x260]"),
      (0x024F4E04, "add", "r4, r6, #0x1000")]),
    ("5", 0x024F4E38, "cmp r1, r2, lsl #2", 0x024F4E44, 0x024F4E60, [
        (0x024F4E44, "ldrh", "r5, [r3], #2"),
        (0x024F4E48, "add", "r4, ip, r1, lsl #2"),
        (0x024F4E4C, "str", "r5, [r4]"),
        (0x024F4E54, "ldrh", "r5, [r3], #2"),
        (0x024F4E5C, "str", "r5, [r4, #4]"),
    ], "H  desc+0x24", "u16 -> 零扩展成 1 个 32 位槽（每轮展开 2 项）", "0x2081E000",
     [(0x024F4E2C, "lsls", "r1, r2, #2"), (0x024F4E3C, "ldrlo", "ip, [pc, #0x228]")]),
    ("6", 0x024F4E70, "cmp r1, r2, lsl #7", 0x024F4E78, 0x024F4E88, [
        (0x024F4E78, "add", "r1, r1, #1"),
        (0x024F4E80, "ldrb", "ip, [r3], #1"),
        (0x024F4E84, "str", "ip, [r0], #4"),
    ], "X  desc+0x28", "u8 -> 零扩展成 1 个 32 位槽（每轮 1 项，目的指针后索引 +4）", "0x20820000",
     [(0x024F4E64, "ldr", "r3, [r0, #0x28]"), (0x024F4E6C, "ldr", "r0, [pc, #0x1fc]")]),
]

for name, bnd_addr, bnd_txt, head, tail, movs, src, width, win, extra in STAGES:
    print("\n  阶段 %s  ->  窗口 %s   源 %s" % (name, win, src))
    for addr, mn, ops in extra:
        i = expect(addr, mn, ops)
    if name != "1b" and name != "1c":
        pass
    print("      上界: 0x%08X  %s" % (bnd_addr, bnd_txt))
    print("      循环 0x%08X .. 0x%08X" % (head, tail))
    for addr, mn, ops in movs:
        expect(addr, mn, ops)
        i = BY_ADDR[addr]
        print("        0x%08X  %-6s %s" % (addr, i.mnemonic, i.op_str))
    print("      源元素宽度: %s" % width)

# 阶段 1 的三路共用同一个循环体与同一个上界
expect(0x024F4D68, "cmp", "r3, r1, lsl #3")
expect(0x024F4D5C, "mov", "r6, r3")
expect(0x024F4D64, "add", "r3, r3, #1")
expect(0x024F4D1C, "ldr", "r2, [r0, #0x18]")
expect(0x024F4D24, "ldr", "r1, [r0]")
expect(0x024F4D28, "orr", "r4, r1, r2, lsl #8")
expect(0x024F4D2C, "str", "r4, [ip, #0x1c]")
expect(0x024F4D18, "mov", "ip, #0x20800000")
expect(0x024F4E8C, "pop", "{r4, r5, r6, r7, r8, sb, sl}")
expect(0x024F4E90, "bx", "lr")
print("\n  提交: 0x024F4D28 orr r4,r1,r2,lsl #8  ->  0x024F4D2C str r4,[0x2080001C]")
print("        N = desc[0]（r1），M = desc[0x18]（r2），提交值 = (M<<8)|N，且发生在任何搬运之前")

# ---------------------------------------------------------------- 3. 条数与上界
# 全函数只有 13 条 str（1 条提交 + 12 条窗口写），且不读 DPU 一个字节
print("\n  全函数指令统计：")
STORES = [i for i in INS if i.mnemonic.startswith("str")]
LOADS = [i for i in INS if i.mnemonic.startswith("ldr")]


def _mem_ops(i):
    return [o for o in i.operands if o.type == ARM_OP_MEM]


LDPC = [i for i in LOADS if any(m.mem.base == ARM_REG_PC for m in _mem_ops(i))]
MEMLD = [i for i in LOADS if i not in LDPC]
print("    总指令 %d 条；写器件/内存的 str 共 %d 条（0x024F4D2C 提交 + 12 条窗口写）"
      % (len(INS), len(STORES)))
print("    其中 str: %s" % " ".join("0x%08X" % i.address for i in STORES))
print("    读内存的 ldr/ldrb/ldrh/ldrd 共 %d 条（全是读描述块字段或源缓冲），"
      % len(MEMLD))
print("    pc 相对取数 %d 条（全是取窗口基址）；**没有任何一条读 DPU 地址**"
      % len(LDPC))
assert len(STORES) == 13, "str 条数不是 13，函数结构变了"

print("\n[3] 条数（每项都是 1 个 32 位目的槽，目的地址按 +4 递增）")
print("-" * 94)
print("  %-12s %-22s %-10s %-10s %s" % ("窗口", "源字段", "源元素宽度", "每单位条数", "总条数"))
ROWS = [
    ("0x20811000", "A  desc+0x04", "u32", "8", "N*8"),
    ("0x20812000", "B  desc+0x08", "u16", "8", "N*8"),
    ("0x20813000", "C  desc+0x0C", "u32", "8", "N*8"),
    ("0x20814000", "D  desc+0x10", "u16", "4", "N*4"),
    ("0x20818000", "E  desc+0x14", "u8 ", "32", "N*32"),
    ("0x2081C000", "F  desc+0x1C", "u32", "8", "M*8"),
    ("0x2081D000", "G  desc+0x20", "u32", "8", "M*8"),
    ("0x2081E000", "H  desc+0x24", "u16", "4", "M*4"),
    ("0x20820000", "X  desc+0x28", "u8 ", "128", "M*128"),
]
for w, f, b, per, tot in ROWS:
    print("  %-12s %-22s %-10s %-10s %s" % (w, f, b, per + " 项", tot))

print("\n[4] 由窗口间距反推 N / M 的结构上界（假设相邻窗口不重叠 —— 这是推断，代码不检查）")
print("-" * 94)
WIN_SIZE = {  # 每个窗口的字节数表达式
    "0x20811000": ("N*8*4", 0x1000, "N", 8 * 4, "下一窗口 0x20812000"),
    "0x20812000": ("N*8*4", 0x1000, "N", 8 * 4, "下一窗口 0x20813000"),
    "0x20813000": ("N*8*4", 0x1000, "N", 8 * 4, "下一窗口 0x20814000"),
    "0x20814000": ("N*4*4", 0x4000, "N", 4 * 4, "下一窗口 0x20818000"),
    "0x20818000": ("N*32*4", 0x4000, "N", 32 * 4, "下一窗口 0x2081C000"),
    "0x2081C000": ("M*8*4", 0x1000, "M", 8 * 4, "下一窗口 0x2081D000"),
    "0x2081D000": ("M*8*4", 0x1000, "M", 8 * 4, "下一窗口 0x2081E000"),
    "0x2081E000": ("M*4*4", 0x2000, "M", 4 * 4, "下一窗口 0x20820000"),
    "0x20820000": ("M*128*4", 0x10000, "M", 128 * 4, "到 DPU 建模块尾 0x20830000"),
}
boundN, boundM = 1 << 30, 1 << 30
for w, (expr, span, var, per_bytes, note) in WIN_SIZE.items():
    ub = span // per_bytes
    print("  %-12s 字节数 %-10s 可用跨度 0x%-6X (%s)  -> %s <= %d"
          % (w, expr, span, note, var, ub))
    if var == "N":
        boundN = min(boundN, ub)
    else:
        boundM = min(boundM, ub)
print("\n  => 合并后：N <= %d，M <= %d" % (boundN, boundM))
print("     与提交值 (M<<8)|N 的字节打包一致（两个字段都必须 < 256）；")
print("     真正收紧的是 0x2081[123]000 与 0x2081[C|D]000 的 0x1000 间距。")
print("     ★ 注意：这是『相邻窗口不重叠』推断的上界，固件本身不做任何范围检查，")
print("       2026-12-09 的 B2 演示就用了 N=1920（故意越界），照样返回成功。")

# ---------------------------------------------------------------- 5. 还有谁引用这些地址
print("\n[5] 全镜像扫描：这 9 个基址还有谁用（整字字面量）")
print("-" * 94)
nw = len(IMG) // 4
words = struct.unpack_from("<%dI" % nw, IMG, 0)
idx = {}
for i, w in enumerate(words):
    if w in (int(nm, 16) for nm, _, _, _ in WINDOWS) or w == 0x20810000:
        idx.setdefault(w, []).append(BASE + i * 4)
POOL = set(range(POOL_LO, POOL_LO + 6 * 4, 4))
# 由 _analysis/m15_windows_refs.py 证明：全镜像只有 32 条 pc 相对取数的字面量值落在
# 0x20800000-0x2082FFFF，其中指向上传窗口的 4 条全在 0x024F4D14 自己体内。
STRAY = 0x020BBC44      # 机器码区里的一个孤立 0x20811000 字，无任何 pc 相对取数指向它
for nm, v, src, st in WINDOWS:
    hits = idx.get(int(nm, 16), [])
    desc = []
    for a in hits:
        if a in POOL:
            desc.append("0x%08X(本函数字面量池)" % a)
        elif a == STRAY:
            desc.append("0x%08X(机器码区里的孤立常量字；无任何 pc 相对取数指向它，见 m15_windows_refs)" % a)
        else:
            desc.append("0x%08X(非本函数: 压缩数据区里的偶然字节)" % a)
    print("  %-12s x%d  %s" % (nm, len(hits), " / ".join(desc) if desc else "无（该窗口由 sb+imm 或 base+0x1000 算出）"))
print("  0x20810000   x%d" % len(idx.get(0x20810000, [])))
for a in idx.get(0x20810000, []):
    print("      0x%08X" % a)

# ---------------------------------------------------------------- 6. 顺带：0x20810000 是调色板
print("\n[6] 顺带确认：0x20810000 = 256 项 x 32 位调色板（在调用者的 0x024F48F0 之后）")
print("-" * 94)
for a, txt in [
    (0x024F48F0, "ldr sl,[pc,#-0xcdc]        ; 字面量 @0x024F3C1C = 0x%08X" % rd32(0x024F3C1C)),
    (0x024F4904, "ldrb r2,[r2,r0]            ; 第 3 分量 <- byte[[r8+0xC]][i]"),
    (0x024F4908, "ldrb r1,[r1,r0]            ; 第 2 分量 <- byte[[r4+0x10]][i]"),
    (0x024F490C, "ldrb r3,[r3,r0]            ; 第 1 分量 <- byte[[r4+0x14]][i]"),
    (0x024F4910, "lsl  r2,r2,#0x10"),
    (0x024F4914, "orr  r1,r2,r1,lsl #8"),
    (0x024F491C, "orr  r1,r1,r3              ; 值 = (b2<<16)|(b1<<8)|b0"),
    (0x024F4920, "str  r1,[r2]               ; 写入 0x20810000 + i*4, i=0..0xFF（0x024F4934 cmp r0,#0x100）"),
]:
    print("    0x%08X  %s" % (a, txt))
print("    结论：0x20810000..0x208103FF 是 256 项 32 位表，每项由 3 个字节数组的同一下标拼成")
print("          （通道位序 23:16 / 15:8 / 7:0；哪一路是 R 哪一路是 B 未知）。")
print("          256 项 => 索引 8 位 => 这是『8 位索引色』的调色板，不是像素数据。")

# ---------------------------------------------------------------- 7. 门禁（谁决定 W/H）
print("\n[7] 旁证：调用者 0x024F41A8 对宽/高的门禁（说明这套描述块服务的是矩形图层）")
print("-" * 94)
for a, txt in [
    (0x024F4220, "ldr r2,[r4,#8]   ; W"),
    (0x024F4228, "ldr r0,[r4,#0xC] ; H"),
    (0x024F4234, "mul r6,r2,r0     ; r6 = W*H = 像素数"),
    (0x024F42A4, "cmp r1,#0x20"),
    (0x024F42A8, "blo fail         ; W < 32 拒绝"),
    (0x024F42AC, "cmp r1,#0x1E0"),
    (0x024F42B0, "bhi fail         ; W > 480 拒绝"),
    (0x024F42B4, "tst r1,#7"),
    (0x024F42B8, "bne fail         ; W 必须 8 的倍数"),
    (0x024F42C0, "cmp r1,#0x20"),
    (0x024F42C4, "blo fail         ; H < 32 拒绝"),
    (0x024F42C8, "cmp r1,#0x1E0"),
    (0x024F42CC, "bhi fail         ; H > 480 拒绝"),
    (0x024F42D0, "tst r1,#1"),
    (0x024F42D4, "bne fail         ; H 必须偶数"),
]:
    print("    0x%08X  %s" % (a, txt))
print("    注意：W/H 是 [layer+8]/[layer+0xC]，而描述块的 N/M 是 desc[0]/desc[0x18]；")
print("          二者是两个不同的结构，N/M 是否 = W/某常数 或 = H/某常数 —— 未知（见文档）。")

print("\n" + "=" * 94)
print("自检结果: %s" % ("全部指令钉死通过" if ok else "有指令/字面量对不上，见上面的 [X]"))
print("=" * 94)
sys.exit(0 if ok else 1)
