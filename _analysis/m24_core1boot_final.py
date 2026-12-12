# -*- coding: utf-8 -*-
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
data = open(IMG, "rb").read(); BASE = 0x02000000
def w(a, n=1):
    o = a - BASE
    return [int.from_bytes(data[o+i*4:o+i*4+4], "little") for i in range(n)]

d = json.load(open(os.path.join(HERE, "m24_core1boot_run.json"), encoding="utf-8"))
c = d["core2"]
print("== 主跑补充字段 ==")
print("  svc_sites_total =", c["svc_sites_total"])
for s in c["svc_sites"]:
    print("    ", s)
print("  unmapped_page_fills =", c["unmapped_page_fills"], c["unmapped_pages"])
print("  skips =", c["skips"], " svc dict =", c["svc"])
def dec(cpsr):
    modes = {0x10:"User",0x11:"FIQ",0x12:"IRQ",0x13:"SVC",0x17:"Abort",0x1B:"Undef",0x1F:"System"}
    return "CPSR=0x%08X mode=%s(N=%d Z=%d C=%d V=%d I=%d F=%d T=%d)" % (
        cpsr, modes.get(cpsr & 0x1F, hex(cpsr & 0x1F)), (cpsr>>31)&1, (cpsr>>30)&1,
        (cpsr>>29)&1, (cpsr>>28)&1, (cpsr>>7)&1, (cpsr>>6)&1, (cpsr>>5)&1)
print("  core1_entry:", c["snap"]["core1_entry"], "->", dec(c["snap"]["core1_entry"]["cpsr"]))
print("  final:", "pc=0x%08X" % c["final_pc"], dec(c["final_cpsr"]))
print("  midr(core2) = 0x%08X  bne_operands(r1=MIDR&0xFFF0, r0=期望)=[0x%08X, 0x%08X]" % (
    c["snap"]["midr"], c["snap"]["bne_operands"][0], c["snap"]["bne_operands"][1]))
print("  spin_values(前5+末1):", c["snap"]["spin_values"])
print("  copy: loop命中=%d 次 copy_regs(末次 r0,r1,r2)=[0x%08X,0x%08X,%d]" % (
    c["snap"]["copy_loop_hits"], c["snap"]["copy_regs"][0], c["snap"]["copy_regs"][1], c["snap"]["copy_regs"][2]))
print("  TCM 参数: ITCM=0x%08X DTCM=0x%08X" % (c["snap"]["tcm_itcm_base_arg"], c["snap"]["tcm_dtcm_base_arg"]))
print("  第二次判交班: r1,r2 = [0x%08X, 0x%08X]" % tuple(c["snap"]["handoff_at_0202_cmp"]))
v = d["variant_1176"]
print()
print("== 变体 1176 ==")
print("  midr=0x%08X  bne_operands=[0x%08X,0x%08X]  ins=%d final_pc=0x%08X skips=%d intr=%s" % (
    v["midr"], v["snap"]["bne_operands"][0], v["snap"]["bne_operands"][1], v["ins"], v["final_pc"], v["skips"], v["intr"]))
print("  copy 校验:", v["copy_verified"]["full_4k_equal"])
print()
print("== 6 组栈 / TCM 的常量池（0x02021098..0x020210B8）==")
for a in range(0x0202109C, 0x020210BC, 4):
    print("   [0x%08X] = 0x%08X" % (a, w(a)[0]))
print("== 拷贝池 ==")
print("   [0x020214F4] = 0x%08X (源)  [0x020214F8] = 0x%08X (目的)" % (w(0x020214F4)[0], w(0x020214F8)[0]))
print("== 初始化表头（0x02021538/3C 为 pc 相对偏移）==")
a0 = w(0x02021538)[0]; a1 = w(0x0202153C)[0]
print("   [0x02021538]=0x%08X [0x0202153C]=0x%08X -> 表 0x%08X..0x%08X 共 %d 项（每项 16 B）" % (
    a0, a1, 0x02021538+a0, 0x02021538+a1, (a1-a0)//16))
print("   表首 3 项:", ["0x%08X" % x for x in w(0x02021538+a0, 12)])
print()
print("  设备/协议常量: [0x02000448]=0x%08X(mask) [0x0200044C]=0x%08X(A9 part) [0x02000450]=0x%08X(交班字地址) [0x02000454]=0x%08X(复位写值)" % (
    w(0x02000448)[0], w(0x0200044C)[0], w(0x02000450)[0], w(0x02000454)[0]))
print("  0x02000428+0xC8 -> [0x020004F0]=0x%08X ; 0x02000434+0xC0 -> [0x020004F4]=0x%08X" % (w(0x020004F0)[0], w(0x020004F4)[0]))
print("  注意 0x02000428 的池是 pc+0xc8: 0x02000428+8+0xc8 = 0x%08X" % (0x02000428+8+0xC8))
print("  0x02000434 ldr r0,[pc,#0xc0]: 0x02000434+8+0xc0 = 0x%08X -> [..] = 0x%08X" % (0x02000434+8+0xC0, w(0x020004F4)[0]))
print("  0x0202010C ldr r0,[pc,#0xf1c] -> 0x%08X ; 0x02020114 ldr r2,[pc,#0xf18] -> 0x%08X" % (
    0x0202010C+8+0xF1C, 0x02020114+8+0xF18))
print("    [0x%08X] = 0x%08X" % (0x0202010C+8+0xF1C, w(0x0202010C+8+0xF1C)[0]))
print("  0x02020288 ldr r0,[pc,#0xda0] -> 0x%08X = 0x%08X ; 0x02020290 ldr r2 [pc,#0xd9c] -> 0x%08X = 0x%08X" % (
    0x02020288+8+0xDA0, w(0x02020288+8+0xDA0)[0], 0x02020290+8+0xD9C, w(0x02020290+8+0xD9C)[0]))
print("  0x02020FF8/FFC 池 -> 源 0x%08X 目的 0x%08X" % (w(0x02020FF8+8+0x4F4)[0], w(0x02020FFC+8+0x4F4)[0]))
print()
d2 = json.load(open(os.path.join(HERE, "m24_core1boot_run.json"), encoding="utf-8"))
print("总耗时:", d2["elapsed_s"], "s ; unicorn", d2["unicorn"], "; 时间", d2["when"])
