# -*- coding: utf-8 -*-
"""E-1：逐个把阻塞任务「叫醒」一次，看它到底会碰什么硬件。

方法（模拟器侧诊断，不改固件、不进基线）：
  1) 从检查点恢复（86 个任务都在等待）
  2) 调用固件自己的 make_ready(0x0213F008) 把**一个** TCB 放到就绪链上
  3) 打开定时器跑 600,000 条指令（= 6 个 tick），让调度器有机会派发它
  4) 统计：DPU(0x20800000) / 显示(0x20000000-0x20040000) / 帧缓冲(0x20A00000)
     以及其它外设写地址 Top5、控制台文本、该任务最终状态
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
MAKE_READY = 0x0213F008
SENTINEL = 0x3F7FF000          # SRAM 里一段未用地址，用作返回陷阱
data = open(IMG, "rb").read(); snap = S.read(SNAP)

RUN_INS = 600_000
results = []
t_all = time.time()

def z(a):
    if 0x20800000 <= a < 0x20830000: return "DPU"
    if 0x20000000 <= a < 0x20040000: return "DISP"
    if 0x20A00000 <= a < 0x20D00000: return "FB"
    if 0x30000000 <= a < 0x40000000: return "IO300"
    if 0xD0000000 <= a < 0xE0000000: return "IO_D000"
    if 0xF8000000 <= a < 0xFC000000: return "IO_F8"
    if 0xFFF00000 <= a < 0xFFFF0000: return "IO_FFF"
    if 0x40000000 <= a < 0x48000000: return "DDR"
    if 0x3F000000 <= a < 0x41000000: return "SRAM"
    if 0x02000000 <= a < 0x03000000: return "IMG"
    return "other"

def r8(mu, a): return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1

for slot in range(NSLOT):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    t = TB + slot*ST
    if r8(mu, t+0x3B) != 2:
        continue
    before = collections.Counter()
    writes = collections.Counter()
    addrs = collections.Counter()
    def on_w(u, access, address, size, value, user, w=writes, ad=addrs):
        w[z(address)] += 1
        ad[address] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    # 用固件自己的 make_ready 唤醒它
    saved = {r: mu.reg_read(r) for r in (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0)}
    mu.reg_write(UC_ARM_REG_LR, SENTINEL)
    mu.reg_write(UC_ARM_REG_R0, t)
    mu.reg_write(UC_ARM_REG_PC, MAKE_READY)
    cpu._stop_reason = ""
    try:
        cpu.run(entry=MAKE_READY, max_ins=cpu.ins + 20_000)
        if mu.reg_read(UC_ARM_REG_PC) != SENTINEL:
            pass
    except Exception as e:
        results.append((slot, "make_ready 异常", str(e)[:60], None, None, None))
        mu.hook_del(hw); continue
    for r, v in saved.items():
        pass
    st_after_ready = r8(mu, t+0x3B)
    # 现在让它跑
    cpu.timer_enable = True
    cpu._stop_reason = ""
    try:
        cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + RUN_INS)
    except Exception as e:
        cpu._stop_reason = "异常:" + str(e)[:40]
    mu.hook_del(hw)
    st = r8(mu, t+0x3B)
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            uart = d.get_text(); break
    top = [(a, n) for a, n in addrs.most_common(4)]
    results.append((slot, "ok", st_after_ready, st, writes, (top, uart, cpu._stop_reason, cpu.timer_ticks)))
    el = time.time() - t_all
    print("槽%2d 就绪后状态=0x%02X 跑后=0x%02X 停止=%s 外设=%s 顶=%s 控制台=%r  (%.0fs)"
          % (slot, st_after_ready, st, cpu._stop_reason, dict(writes.most_common(4)),
             ["0x%08X:%d" % x for x in top], uart[:20], el), flush=True)

print()
print("== 汇总：碰过 DPU/显示的任务 ==")
for slot, tag, a, b, w, extra in results:
    if w and (w.get("DPU") or w.get("DISP") or w.get("FB")):
        print("  槽%2d DPU=%d DISP=%d FB=%d 顶=%s 控制台=%r"
              % (slot, w.get("DPU",0), w.get("DISP",0), w.get("FB",0),
                 ["0x%08X:%d" % x for x in extra[0]], extra[1][:30]))
print()
print("== 汇总：全部任务的 IO 写入类别 ==")
for slot, tag, a, b, w, extra in results:
    print("  槽%2d 就绪=0x%02X 终态=0x%02X %s" % (slot, a if isinstance(a,int) else -1,
          b if isinstance(b,int) else -1, dict(w.most_common(6)) if w else tag))
print("总用时 %.0fs" % (time.time()-t_all))
