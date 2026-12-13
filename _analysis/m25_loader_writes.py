# -*- coding: utf-8 -*-
"""M25-4：动态复核 —— A9 主核跑 3,500,000 条，对 [0x00100000,0x00102800) 写了多少次？

三个实验：
  A  镜像原样（strict，该区间在宿主 Cpu 里**未映射**）：看是否有写**企图**（走 unmapped 钩子），
     以及是否真的执行到该区间。
  B  把 [0x00100000,0x00110000) 当"观测影子"补零映射（与 board 里其它 SHADOW 外设同性质）：
     这样**真写**会落到 MEM_WRITE 钩子上，一次不漏地计数（主判据）。
  C  对照组：第二核（C-Core）按 m24 的协议从复位跑到 1,200,000 条 —— 它的初始化表**确实**在拷
     0x00102800+，用来证明"钩子能抓到装载写"，并看那 10 KB 有没有被它自己的异常栈写。
主统计窗口 [0x00100000,0x00102800)；对照窗口 [0x00102800,0x00103800)。
只读镜像；不写 k3ii/。
"""
import sys, os
import collections, json, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.abspath(__file__))
from unicorn import (UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_FETCH, UC_HOOK_MEM_UNMAPPED)
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin")
img = open(IMG, "rb").read()
BASE = 0x02000000
RESET = 0x02000200
LO, HI = 0x00100000, 0x00102800            # 主统计窗口
HI2 = 0x00110000                          # 观测影子覆盖到哪
CTRL_LO, CTRL_HI = 0x00102800, 0x00103800  # 对照窗口（C-Core 初始化表要拷到这里）
MAXINS = 3_500_000
COPY_FNS = (0x02021540, 0x02021568)

SITES = {}
jf = os.path.join(HERE, "m25_loader_lits.json")
if os.path.exists(jf):
    for rec in json.load(open(jf, encoding="utf-8")):
        SITES[rec["pc"]] = rec


def run_a9(tag, shadow, max_ins=MAXINS):
    print("=" * 84)
    print("%s ：A9 主核，入口 0x%08X，max_ins=%d，影子映射=%s"
          % (tag, RESET, max_ins, "是" if shadow else "否"))
    print("=" * 84)
    host = Cpu(img)
    host.timer_enable = False
    if shadow:
        # 观测影子：只是让写能落地被计数（不改 k3ii/ 的 board 定义）
        host.mu.mem_map(LO, HI2 - LO)
        host.mu.mem_write(LO, bytes(HI2 - LO))
        host.space.add("shadow-itcm-head", LO, HI2 - LO)
    st = {"w": 0, "r": 0, "f": 0, "un": 0, "first": [], "pcw": collections.Counter(),
          "un_first": [], "un_pc": collections.Counter(), "fetch_pc": [],
          "sites": collections.Counter(), "ins_at_w": []}

    def on_w(u, acc, addr, size, value, user):
        if LO <= addr < HI2:
            st["w"] += 1
            st["pcw"][u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF] += 1
            if len(st["first"]) < 20:
                st["first"].append((host.ins, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                                    addr, size, value & 0xFFFFFFFF))

    def on_r(u, acc, addr, size, value, user):
        if LO <= addr < HI2:
            st["r"] += 1

    def on_f(u, acc, addr, size, value, user):
        if LO <= addr < HI2:
            st["f"] += 1
            if len(st["fetch_pc"]) < 10:
                st["fetch_pc"].append(addr)

    def on_un(u, acc, addr, size, value, user):
        if LO <= addr < HI2:
            st["un"] += 1
            st["un_pc"][u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF] += 1
            if len(st["un_first"]) < 20:
                st["un_first"].append((host.ins, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                                       addr, size, acc))

    def on_c(u, addr, size, user):
        r = SITES.get(addr)
        if r is not None:
            st["sites"][addr] += 1

    # 阳性对照：DRAM 前 1 MB 的写必须被同一个钩子机制数到，否则说明钩子没接上
    ctl = {"w": 0}

    def on_w_ctl(u, acc, addr, size, value, user):
        if 0x40000000 <= addr < 0x40100000:
            ctl["w"] += 1

    host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=LO, end=HI2 - 1)
    host.mu.hook_add(UC_HOOK_MEM_READ, on_r, begin=LO, end=HI2 - 1)
    host.mu.hook_add(UC_HOOK_MEM_FETCH, on_f, begin=LO, end=HI2 - 1)
    host.mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_un)
    host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w_ctl)
    if SITES:
        host.mu.hook_add(UC_HOOK_CODE, on_c)
    t0 = time.perf_counter()
    res = host.run(entry=RESET, max_ins=max_ins)
    dt = time.perf_counter() - t0
    print("  实跑 %d 条，%.1f s，停因 %r，末 pc=%s，journal=%d 条"
          % (res["instructions"], dt, res["stop_reason"], res["pc"], res["journal"]))
    print("  [主判据] 落在 [0x%08X,0x%08X) 的写：%d 次" % (LO, HI, st["w"]))
    print("           落在 [0x%08X,0x%08X)（含对照窗口 [0x%08X,0x%08X)）的写：%d 次"
          % (LO, HI2, CTRL_LO, CTRL_HI,
             sum(c for _k, c in [(0, st["w"])])))
    print("  读 %d 次 / 取指 %d 次 / 未映射访问企图 %d 次" % (st["r"], st["f"], st["un"]))
    print("  [阳性对照] 同一钩子机制数到 DRAM 0x40000000-0x400FFFFF 的写：%d 次" % ctl["w"])
    if st["first"]:
        print("  前 20 条写（ins, pc, addr, size, value）：")
        for t in st["first"]:
            print("     ins=%-8d pc=0x%08X addr=0x%08X size=%d value=0x%08X" % t)
        print("  写者 PC 分布：%s" % [(("0x%08X" % p), c) for p, c in st["pcw"].most_common(8)])
    if st["un_first"]:
        print("  未映射访问企图（前 20）：")
        for t in st["un_first"]:
            print("     ins=%-8d pc=0x%08X addr=0x%08X size=%d acc=%s" % t)
    if st["fetch_pc"]:
        print("  取指发生在该区间的 PC：%s" % ["0x%08X" % a for a in st["fetch_pc"]])
    print("  静态站点里**被执行到**的：%d 个 / %d 个" % (len(st["sites"]), len(SITES)))
    for p, c in st["sites"].most_common(12):
        r = SITES[p]
        print("     0x%08X  执行 %d 次  值=0x%08X  静态类=%s" % (p, c, r["val"], r["kind"]))
    print("  journal 里对应该区间的记录：%d 条"
          % sum(1 for rec in host.journal.records
                if hasattr(rec, "addr") and LO <= rec.addr < HI2))
    print()
    return st, res


stA, resA = run_a9("实验 A", shadow=False)
stB, resB = run_a9("实验 B", shadow=True)
stD, resD = run_a9("实验 D（跑到自然停）", shadow=True, max_ins=20_000_000)

# ---------- 实验 C：第二核（对照，证明钩子抓得到装载写） ----------
print("=" * 84)
print("实验 C（对照）：第二核（C-Core）从复位 0x02000200 跑 1,200,000 条")
print("  目的：证明 MEM_WRITE 钩子确实抓得到「把内容装进 ITCM」的写；并看那 10 KB 是否被自己的异常栈写。")
print("=" * 84)
host = Cpu(img)
host.timer_enable = False
got = {"v": None}


def on_hw(u, a, address, size, value, user):
    if address <= 0xC0001FFC < address + size and value:
        got["v"] = value & 0xFFFFFFFF


host.mu.hook_add(UC_HOOK_MEM_WRITE, on_hw)
host.run(entry=RESET, max_ins=700_000)
sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP
stC = {"n": 0, "spin": 0, "del": False, "w": 0, "wc": 0, "first": [], "pcw": collections.Counter(),
       "addrs": [], "ctrl": 0, "low": [], "top": [], "low_pc": collections.Counter(),
       "mode": collections.Counter(), "top_mode": collections.Counter()}


stC["sites"] = collections.Counter()
SITE_KIND = {k: v["kind"] for k, v in SITES.items()}


def on_code_c(u, address, size, user):
    stC["n"] += 1
    if address in SITE_KIND:
        stC["sites"][address] += 1
    if address == 0x02000424:
        stC["spin"] += 1
        if not stC["del"] and stC["spin"] >= 2:
            u.mem_write(0xC0001FFC, got["v"].to_bytes(4, "little"))
            stC["del"] = True


def on_w_c(u, acc, addr, size, value, user):
    pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    if 0x40000000 <= addr < 0x40100000:
        stC["ctrl"] += 1
    if LO <= addr < HI:
        stC["addrs"].append(addr)
        mode = u.reg_read(UC_ARM_REG_CPSR) & 0x1F
        sp = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
        rec = (stC["n"], pc, addr, size, value & 0xFFFFFFFF, mode, sp)
        if addr >= 0x00102700:
            stC["top_mode"][mode] += 1
            if len(stC["top"]) < 6:
                stC["top"].append(rec)
        else:
            stC["low_pc"][pc] += 1
            if len(stC["low"]) < 12:
                stC["low"].append(rec)
        stC["w"] += 1
        stC["pcw"][pc] += 1
        if len(stC["first"]) < 20:
            stC["first"].append((stC["n"], pc, addr, size, value & 0xFFFFFFFF))
    if CTRL_LO <= addr < CTRL_HI:
        stC["wc"] += 1


uc.hook_add(UC_HOOK_CODE, on_code_c)
uc.hook_add(UC_HOOK_MEM_WRITE, on_w_c, begin=LO, end=HI2 - 1)
sc.reset()
uc.reg_write(UC_ARM_REG_PC, RESET)
sc.pc = RESET
t0 = time.perf_counter()
while stC["n"] < 1_200_000:
    r = sc.run(max_ins=100_000, timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]:
        break
print("  C-Core 实跑 %d 条，%.1f s，停因 %r guard=%r 末 pc=0x%08X"
      % (stC["n"], time.perf_counter() - t0, r["reason"], r["guard"], r["pc"]))
print("  [对照] 写进 [0x%08X,0x%08X)（初始化表要装的内容）：%d 次  <= 钩子抓得到装载写" % (CTRL_LO, CTRL_HI, stC["wc"]))
print("  [阳性对照] 同一钩子数到 DRAM 0x40000000-0x400FFFFF 的写：%d 次" % stC["ctrl"])
if stC["addrs"]:
    lo_w, hi_w = min(stC["addrs"]), max(stC["addrs"])
    print("  写地址范围：min=0x%08X  max=0x%08X（窗口顶 0x%08X，即离栈顶 %d 字节）"
          % (lo_w, hi_w, HI, HI - lo_w))
    # 256 B 分桶：看是"整段装载"还是"只在栈顶附近"
    bk = collections.Counter((a - LO) // 0x100 for a in stC["addrs"])
    print("  按 256 B 分桶（桶号 0..39；39 = 0x00102700-0x001027FF）：")
    line = []
    for b in range(40):
        line.append("%2d:%d" % (b, bk.get(b, 0)))
    for i in range(0, 40, 8):
        print("     " + "  ".join(line[i:i + 8]))
    print("  写地址 < 0x00102700（离栈顶 > 0x100 字节）的次数：%d"
          % sum(1 for a in stC["addrs"] if a < 0x00102700))
    print("  写地址 < 0x00100300（异常栈 0x00100200 附近）的次数：%d"
          % sum(1 for a in stC["addrs"] if a < 0x00100300))
    print("  顶部（0x00102700-0x001027FF）的写按 CPSR 模式：%s"
          % {(("0x%02X" % m)): c for m, c in stC["top_mode"].items()})
    print("  低处（<0x00102700）的写：%d 次，写者 PC：%s"
          % (sum(stC["low_pc"].values()), [(("0x%08X" % p), c) for p, c in stC["low_pc"].most_common(8)]))
    print("  写明细（ins/pc/addr/size/value/CPSR模式/SP）—— 用来判「是栈帧还是装载」：")
    seen = set()
    for t in stC["top"] + stC["low"]:
        if t[:3] in seen:
            continue
        seen.add(t[:3])
        print("     ins=%-8d pc=0x%08X addr=0x%08X size=%d value=0x%08X mode=0x%02X sp=0x%08X" % t)
print("  [主判据] 写进 [0x%08X,0x%08X)：%d 次" % (LO, HI, stC["w"]))
if stC["first"]:
    print("  前 20 条写（C-Core ins, pc, addr, size, value）：")
    for t in stC["first"]:
        print("     ins=%-8d pc=0x%08X addr=0x%08X size=%d value=0x%08X" % t)
    print("  写者 PC 分布：%s" % [(("0x%08X" % p), c) for p, c in stC["pcw"].most_common(8)])
    print("  其中 pc 是拷贝助手（0x02021540/0x02021568）的写：%d 次"
          % sum(c for p, c in stC["pcw"].items() if p in COPY_FNS))
print("  C-Core 执行到的静态字面量站点：%d / %d 个" % (len(stC["sites"]), len(SITES)))
for p, c in stC["sites"].most_common(10):
    print("     0x%08X 执行 %d 次  静态类=%s" % (p, c, SITE_KIND[p]))

print()
print("=" * 84)
print("总表")
print("=" * 84)
print("  A（strict，未映射）  写 %d 次 / 写企图 %d 次 / 取指 %d 次"
      % (stA["w"], stA["un"], stA["f"]))
print("  B（影子映射）        写 %d 次 / 取指 %d 次" % (stB["w"], stB["f"]))
print("  D（跑到自然停 %d 条，停因 %r）写 %d 次 / 取指 %d 次"
      % (resD["instructions"], resD["stop_reason"], stD["w"], stD["f"]))
print("  C（第二核对照）      写 [0x00100000,0x00102800) %d 次；写 [0x00102800,0x00103800) %d 次"
      % (stC["w"], stC["wc"]))
