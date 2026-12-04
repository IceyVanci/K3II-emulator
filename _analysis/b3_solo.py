
# -*- coding: utf-8 -*-
"""B-3：独立实例跑 C-Core（按 A9 的真实映射清单建内存 + SVC 异常入口 + PC 护栏）。

内存清单不再手写，而是直接照抄 A9 的 mem_regions：
  * ROM 区（0x02000000 起）拷贝真实字节；
  * 2 GB DRAM 只取固件实际用的前 12 MB（0x40000000-0x40BFFFFF）并拷贝；
  * 其余外设区一律零页映射（够它读，不会触发 unmapped 风暴）；
  * C-Core 自己的两块 SRAM（0x00100000 / 0x01000000）额外映射。
这样 unmapped 事件几乎为 0，速度才正常（上一版每个外设访问都 try 一次 mem_map，
异常开销把速度拖到 400 微秒/条）。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_SPSR)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
a9, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)

ROM = (0x02000000, 0x0300F000)
DRAM = (0x40000000, 0x40C00000)
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
mapped, copied = [], []
for b, e, p in a9.mu.mem_regions():
    size = e - b + 1
    if size > 0x2000000:
        continue
    lo, hi = b, e + 1
    if lo < ROM[1] and ROM[0] < hi:            # 与 ROM 相交 -> 只取 ROM 内那一段
        lo, hi = max(lo, ROM[0]), min(hi, ROM[1])
    elif DRAM[0] <= lo < DRAM[1]:              # DRAM -> 只取前 12 MB
        lo, hi = lo, min(hi, DRAM[1])
    try:
        uc.mem_map(lo, hi - lo)
    except Exception:
        continue
    mapped.append((lo, hi - lo))
    try:
        uc.mem_write(lo, bytes(a9.mu.mem_read(lo, hi - lo)))
        copied.append(lo)
    except Exception:
        pass
for base, size in ((0x00010000, 0x000F0000), (0x00100000, 0x00100000), (0x01000000, 0x00100000)):
    try:
        uc.mem_map(base, size); mapped.append((base, size))
    except Exception:
        pass
print("映射 %d 区, 其中拷贝 %d 区, 合计 %.1f MB"
      % (len(mapped), len(copied), sum(s for _, s in mapped)/1048576.0), flush=True)

SVC_MODE = os.environ.get("SVC_MODE", "noop")
print("SVC 处理方式: %s" % SVC_MODE, flush=True)

SKIP = collections.Counter()
def on_invalid(u, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    try: SKIP[int.from_bytes(bytes(u.mem_read(pc, 4)), "little")] += 1
    except Exception: pass
    u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(UC_HOOK_INSN_INVALID, on_invalid)

NEW, TRIED = [], set()
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    if page in TRIED or len(TRIED) > 20000:
        return False
    TRIED.add(page)
    try:
        u.mem_map(page, 0x1000)
        NEW.append(page)
    except Exception:
        pass
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)

SVC = collections.Counter()
def on_intr(u, intno, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    # Unicorn 的 UC_HOOK_INTR 在 ARM 上把 **SWI/SVC 的立即数** 放在 intno 里。
    # 上一版去 PC 处读指令字再 &0xFFFFFF，拿到的是 0xA0F00E 这种垃圾，
    # 于是分派表判断号段 4..0x1B 全部不中、一路走到错误出口 —— 那才是"死循环"的真相。
    SVC[intno] += 1
    if SVC_MODE == "vector":
        # 走共享向量表。实测会陷入「向量->分派->再 SVC」的循环（1,929,698 次/5 万条）。
        old = u.reg_read(UC_ARM_REG_CPSR)
        u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x13 | 0xC0)
        try: u.reg_write(UC_ARM_REG_SPSR, old)
        except Exception: pass
        u.reg_write(UC_ARM_REG_LR, pc + 4)
        u.reg_write(UC_ARM_REG_PC, 0x08)
        return True
    if SVC_MODE == "direct":
        # 绕过向量表，直接跳进 C-Core 自己的分派器（见主文档 §78）：
        #   0..5   -> 0x020B4EC4（共享库里的分派器，自己会读 [lr-4] 取号）
        #   6..0x10 -> ITCM 里 0x37AC 的跳转表
        target = None
        if 0 <= intno <= 5:
            target = 0x020B4EC4
        elif 6 <= intno <= 0x10:
            try:
                target = int.from_bytes(bytes(u.mem_read(0x37AC + (intno - 6) * 4, 4)), "little")
            except Exception:
                target = None
        if target:
            old = u.reg_read(UC_ARM_REG_CPSR)
            u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x13 | 0xC0)
            try: u.reg_write(UC_ARM_REG_SPSR, old)
            except Exception: pass
            u.reg_write(UC_ARM_REG_LR, pc + 4)
            u.reg_write(UC_ARM_REG_PC, target)
            return True
    # no-op 变体：当作「已由另一个核代做的服务」，返回 0 后继续。
    u.reg_write(UC_ARM_REG_R0, 0)
    u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(UC_HOOK_INTR, on_intr)

RANGES = ((0x0, 0x10000), (0x100000, 0x200000), (0x1000000, 0x1100000),
          (0x2000000, 0x300F000), (0x4000000, 0x40C00000), (0xC0000000, 0xC0010000))
GUARD = [None]
def on_code(u, address, size, user):
    for lo, hi in RANGES:
        if lo <= address < hi:
            return
    GUARD[0] = address
    u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_code)

WATCH = {"n": 0, "first": None}
def on_write(u, access, address, size, value, user):
    if 0x40006944 <= address < 0x40007830:
        WATCH["n"] += 1
        if WATCH["first"] is None:
            WATCH["first"] = (u.reg_read(UC_ARM_REG_PC), address, value)
uc.hook_add(UC_HOOK_MEM_WRITE, on_write, 1, 0, 0x40006944, 0x40007830)

def rd(a):
    try: return int.from_bytes(bytes(uc.mem_read(a, 4)), "little")
    except Exception: return None
def entries():
    out = []
    for i in range(0x13D):
        w2 = rd(0x40006944 + i*12 + 8)
        if w2: out.append((i, w2))
    return out

uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100
TOTAL = 0
t0 = time.time()
for rnd in range(600):
    GUARD[0] = None
    try:
        # timeout 是微秒，双保险：万一卡在某条指令上也能返回
        uc.emu_start(pc, 0, timeout=20_000_000, count=10_000)
        TOTAL += 10_000; pc = uc.reg_read(UC_ARM_REG_PC); why = "count"
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC); why = str(e)[:56]
    ents = entries()
    if rnd % 5 == 0 or why != "count" or GUARD[0] or ents:
        print("轮 %3d pc=0x%08X %-22s 登记写=%d 项=%d SVC=%d 新页=%d %.0fs %s"
              % (rnd, pc, why, WATCH["n"], len(ents), sum(SVC.values()), len(NEW),
                 time.time()-t0, ("GUARD 0x%08X" % GUARD[0]) if GUARD[0] else ""), flush=True)
    if why != "count" or GUARD[0]:
        break
    have = {rid for rid, _ in ents}
    want = {0x31, 0x32, 0x33, 0x42, 0x91, 0xA0, 0xA1, 0x138}
    if want <= have:
        print("   按键相关的 8 个 id 全部登记，收", flush=True); break
    if time.time() - t0 > 420:
        print("   时间到，收（还缺 %s）" % (" ".join("0x%03X" % i for i in sorted(want-have))), flush=True); break

print()
print("累计 ~%d 条 %.0fs ; 跳过未实现 %d ; SVC %d 次 %s"
      % (TOTAL, time.time()-t0, sum(SKIP.values()), sum(SVC.values()),
         ", ".join("0x%X x%d" % kv for kv in SVC.most_common(8))), flush=True)
print("首次写登记区 %r ; 自动映射 %d 页" % (WATCH["first"], len(NEW)), flush=True)
try: print("SRAM 0x01002400: %s" % bytes(uc.mem_read(0x01002400,16)).hex(" "), flush=True)
except Exception as e: print("SRAM 读不到 %r" % (e,), flush=True)
ents = entries()
print("=== 资源登记表 %d 项 ===" % len(ents), flush=True)
for rid, obj in ents[:40]:
    p10, m24, idb = rd(obj+0x10), rd(obj+0x24), rd(obj+4)
    print("  id 0x%03X obj=%08X 自报id=0x%X +0x10=%s +0x24=%s"
          % (rid, obj, idb or 0, ("0x%08X"%p10) if p10 is not None else "--",
             ("0x%08X"%m24) if m24 is not None else "--"), flush=True)
