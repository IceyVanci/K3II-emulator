# -*- coding: utf-8 -*-
"""m41: ARMv7 short-descriptor 权限语义 —— AP / XN / domain / 模式 的实测矩阵。

【为什么做这个探针】
E53 的矩阵只测了 AP=2、AP=3，于是把 0x912（bits[11:10]=2）误读成「AP=2（仅特权）」（旧说法，本报告更正），
并推出「模拟器只看 XN」「真机 AP=2 也挡 User 取指」「清 XN 顺带放松 AP」（旧说法，均作废）。这些都不对：
ARMv7 short-descriptor 的 AP 编码（Linux arch/arm/include/asm/pgtable-2level-hwdef.h）：
  PMD_SECT_XN = 1<<4 ; PMD_SECT_AP_WRITE = 1<<10 ; PMD_SECT_AP_READ = 1<<11 ; PMD_SECT_APX = 1<<15
  AP[1:0] (bits[11:10])：1=UNO_SRW（特权 RW / 用户无） 2=URO_SRW（特权 RW / 用户只读） 3=URW_SRW（全权）
  指令读取权限由 AP + XN 共同决定；domain 由 DACR 决定（3=manager 跳过权限检查，1=client 检查）。
固件 0x020B4CD4..0x020B4D18 把 DACR 写成 0x5555FFFF ⇒ domain 0-7 = manager，domain 8-15 = client。
低 1MB 的描述符 0x912：domain 8（client）、AP=2（用户只读/特权读写）、XN=1。
其余段（ITCM/SRAM/ROM/DRAM）描述符是 domain 0（manager）→ AP/XN 都被跳过。

本脚本两部分：
  A. 合成环境微矩阵（快）：AP∈{1,2,3} × XN∈{0,1} × domain∈{0,8} × 模式∈{特权,User} × DACR∈{0x5555FFFF,0xFFFFFFFF}
  B. 真固件第二核（慢，~2 分钟）：改 L1[0] 的 AP/XN/domain，看 0x3C 在 User 模式是否被执行
"""
import pathlib, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# ---------------- A. 合成微矩阵 ----------------
import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UcError
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP

TTBR = 0x40000000
SCTLR = 0x00C5127F
CODE = 0x20000000
TARGET = 0x00000000
STACK = 0x20080000

# 0x00 ldr r0,[pc,#0x18] -> 0x20 DACR ; 0x04 mcr c3 ; 0x08 ldr -> 0x24 TTBR ; 0x0C mcr c2 ;
# 0x10 ldr -> 0x28 SCTLR ; 0x14 mcr c1 ; 0x18 ldr -> 0x2C TARGET ; 0x1C mov pc,r0
BOOT_TMPL = [
    0xE59F0018, 0xEE030F10, 0xE59F0014, 0xEE020F10,
    0xE59F0010, 0xEE010F10, 0xE59F000C, 0xE1A0F000,
]

def section(pa, ap, xn, dom, c=1, b=1, tex=0):
    e = 0x2 | (pa & 0xFFF00000) | ((ap & 3) << 10) | ((dom & 0xF) << 5) | ((tex & 7) << 12)
    if c: e |= 0x8
    if b: e |= 0x4
    if xn: e |= 0x10
    return e

def micro(ap, xn, dom, user, dacr):
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(0x00000000, 0x1000)
    uc.mem_map(CODE, 0x1000)
    uc.mem_map(STACK, 0x1000)
    uc.mem_map(TTBR, 0x4000)
    uc.mem_write(TARGET, (0xE3A00022).to_bytes(4, "little") + (0xEAFFFFFE).to_bytes(4, "little"))
    words = BOOT_TMPL + [dacr & 0xFFFFFFFF, TTBR, SCTLR, TARGET]
    uc.mem_write(CODE, b"".join(w.to_bytes(4, "little") for w in words))
    uc.mem_write(TTBR, section(0, ap, xn, dom).to_bytes(4, "little"))
    uc.mem_write(TTBR + 0x200 * 4, section(CODE, 3, 0, 0).to_bytes(4, "little"))
    st = {"seq": [], "intr": []}
    def onc(u, address, size, user_):
        st["seq"].append(address)
        if len(st["seq"]) > 20: u.emu_stop()
    def oni(u, intno, user_):
        st["intr"].append((intno, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
        u.emu_stop()
    uc.hook_add(UC_HOOK_CODE, onc); uc.hook_add(UC_HOOK_INTR, oni)
    uc.reg_write(UC_ARM_REG_SP, STACK + 0x800)
    uc.reg_write(UC_ARM_REG_PC, CODE)
    try:
        uc.emu_start(CODE, CODE + 0x1C, count=20, timeout=2_000_000)
    except UcError as e:
        return {"ok": False, "err": str(e)[:40], "intr": st["intr"]}
    if user:
        uc.reg_write(UC_ARM_REG_CPSR, 0x10 | 0xC0)
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    st["seq"].append(pc)
    try:
        uc.emu_start(pc, 0xFFFFFFF0, count=6, timeout=2_000_000)
    except UcError as e:
        st["err"] = str(e)[:40]
    ok = any(a == 0 for a in st["seq"])
    return {"ok": ok, "intr": st["intr"][:2], "err": st.get("err")}

print("== 描述符解码（bits[11:10]=AP[1:0]，bit4=XN，bits[8:5]=domain；AP: 1=UNO_SRW 特权仅, 2=URO_SRW 用户只读, 3=URW_SRW 全权）==")
AP_NAME = {1: "UNO_SRW(特权仅)", 2: "URO_SRW(用户只读)", 3: "URW_SRW(全权)"}
def decode(d):
    return "type=%d PA=0x%08X AP=%d(%s) XN=%d dom=%d" % (d & 3, d & 0xFFF00000, (d >> 10) & 3,
        AP_NAME.get((d >> 10) & 3, "?"), (d >> 4) & 1, (d >> 5) & 0xF)
for d in (0x00000912, 0x00000902, 0x00000502, 0x00000D12, 0x00000012, 0x00100C12, 0x02000C1A):
    print("   0x%08X  %s" % (d, decode(d)))
print("   DACR 0x5555FFFF：dom0-7 = 0b11(manager)，dom8-15 = 0b01(client)；DACR 0xFFFFFFFF = 全 manager")
print()
print("== A. 合成环境：Unicorn %s 的取指权限矩阵 ==" % unicorn.__version__)
print("   (section 描述符 VA=0 → PA=0；代码桥在 0x20000000 用 dom0/AP3/XN0；DACR 决定 dom 是 manager 还是 client)")
for dacr, dacr_tag in ((0x5555FFFF, "固件同款 0x5555FFFF (dom0-7 manager, dom8-15 client)"),
                       (0xFFFFFFFF, "全 manager 0xFFFFFFFF（m31e 旧假设；应全放行）")):
    print("   DACR=%s" % dacr_tag)
    print("     dom  mode   AP=1          AP=2          AP=3")
    for dom in (0, 8):
        for user, mtag in ((False, "特权"), (True, "User")):
            cells = []
            for ap in (1, 2, 3):
                r = [micro(ap, 0, dom, user, dacr), micro(ap, 1, dom, user, dacr)]
                cells.append("XN0:%-5s XN1:%-5s" % ("OK" if r[0]["ok"] else "FAULT", "OK" if r[1]["ok"] else "FAULT"))
            print("     dom%d %-5s %s" % (dom, mtag, "  ".join(cells)))

# ---------------- B. 真固件第二核 ----------------
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot

img = (ROOT / "_analysis" / "p0_image.bin").read_bytes()

def real(tag, l1_value, max_ins=470_000):
    cpu = Cpu(img); cpu.timer_enable = False
    value = core2boot.host_handoff(cpu)
    sc = SC2.SecondCore(cpu, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "del": False, "hits": [], "patched": False, "intr": []}
    def onc(u, a, s, user):
        st["n"] += 1
        if a == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4, "little")); st["del"] = True
        if a == 0x020B4D48 and not st["patched"]:
            u.mem_write(0x40000000, l1_value.to_bytes(4, "little")); st["patched"] = True
        if a == 0x3C and len(st["hits"]) < 2:
            st["hits"].append((st["n"], u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
        if st["n"] >= max_ins: u.emu_stop()
    def oni(u, intno, user):
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        if intno != 2 and len(st["intr"]) < 4:
            st["intr"].append((st["n"], intno, hex(pc), hex(u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF)))
    uc.hook_add(UC_HOOK_CODE, onc); uc.hook_add(UC_HOOK_INTR, oni)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY); sc.pc = core2boot.ENTRY
    while st["n"] < max_ins:
        r = sc.run(max_ins=min(100000, max_ins - st["n"]), timeout_s=90)
        if r["reason"] != "count" or r["guard"]: break
        if getattr(sc, "unknown_intr", None): break
    print("   %-32s L1[0]=0x%08X  ins=%-7d 0x3C=%-5s 非SVC异常=%r 末PC=0x%08X 模式=0x%02X" % (
        tag, l1_value, st["n"], bool(st["hits"]), st["intr"][:2],
        uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_CPSR) & 0x1F), flush=True)

print("\n== B. 真固件第二核（改 L1[0] 的 AP/XN/domain；470k 预算；0x912 原样 = AP2 XN1 dom8）==")
real("AP1 XN0 dom8 (0x502) → 期望 User 拒", 0x00000502)
real("AP2 XN0 dom8 (0x902) → 期望放行", 0x00000902)
real("AP2 XN1 dom8 (0x912 原样) → 拒", 0x00000912)
real("AP3 XN1 dom8 (0xD12) → 拒", 0x00000D12)
real("AP0 XN1 dom0 manager (0x012) → 放行", 0x00000012)
