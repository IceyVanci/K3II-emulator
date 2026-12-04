# -*- coding: utf-8 -*-
"""E-5：中断号扫描 —— 逐个把「系统 tick」改投到 0..160 号中断线上，看哪一号能推动系统。

为什么这么做：静默稳态下唯一的输入就是中断。固件的中断分发是按「中断号」查表的，
所以把定时器模型投递的号换成 N，就等于「N 号硬件来了一次中断」。

诊断性质说明：为了让 N 号线路真的能被取走，脚本会强制把中断控制器的使能位补上
（这是模拟器侧的实验手段，不是固件改动，也不进基线）。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
data = open(IMG, "rb").read(); snap = S.read(SNAP)
RUN = 500_000

def dist(mu):
    c = collections.Counter()
    for s in range(NSLOT):
        try: c[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B, 1)), "little")] += 1
        except Exception: break
    return dict(sorted(c.items()))

BASE_DIST = None
out = []
t_all = time.time()
for n in list(range(0, 161)):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    d0 = dist(mu)
    if BASE_DIST is None: BASE_DIST = d0
    cnt = {"dpu": 0, "disp": 0, "fb": 0}
    def on_w(u, access, address, size, value, user, c=cnt):
        if 0x20800000 <= address < 0x20830000: c["dpu"] += 1
        elif 0x20000000 <= address < 0x20300000: c["disp"] += 1
        elif 0x20A00000 <= address < 0x20D00000: c["fb"] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    pcs = collections.Counter()
    def on_c(u, address, size, user, p=pcs):
        p[address] += 1
    hc = mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x03000000)
    cpu.timer_enable = True
    cpu.timer_irq = n
    # 强制补上使能位，让这一号线真的能被取走
    try:
        cpu.timer.irq_enable_bits = cpu.timer.irq_enable_bits | (1 << (n & 31))
    except Exception:
        pass
    tk0, irq0 = cpu.timer_ticks, cpu.irqs_taken
    cpu._stop_reason = ""
    try:
        cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + RUN)
    except Exception:
        cpu._stop_reason = "异常"
    mu.hook_del(hw); mu.hook_del(hc)
    d1 = dist(mu)
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text(); break
    changed = d1 != d0
    out.append((n, d1, changed, cpu.irqs_taken-irq0, cpu.timer_ticks-tk0,
                dict(cnt), uart[:60], [("0x%08X" % k, v) for k, v in pcs.most_common(3)]))
    flag = "** 变化 **" if changed else ""
    if changed or (cpu.irqs_taken-irq0) > 0 or cnt["dpu"] or cnt["disp"]:
        print("irq %-3d 取中断=%-4d ticks=%-3d 分布=%s DPU=%d DISP=%d FB=%d 控制台=%r 热点=%s %s"
              % (n, cpu.irqs_taken-irq0, cpu.timer_ticks-tk0, d1, cnt["dpu"], cnt["disp"],
                 cnt["fb"], uart[:40], out[-1][7], flag), flush=True)

print()
print("基线分布 %s" % BASE_DIST)
print()
print("== 让 TCB 分布发生变化的中断号 ==")
any_ch = False
for n, d1, changed, taken, ticks, cnt, uart, hot in out:
    if changed:
        any_ch = True
        print("  irq %-3d -> %s  取中断=%d DPU=%d DISP=%d 热点=%s" % (n, d1, taken, cnt["dpu"], cnt["disp"], hot))
if not any_ch: print("  （0..160 全都不能改变分布）")
print()
print("== 真的取走了中断的号 ==")
for n, d1, changed, taken, ticks, cnt, uart, hot in out:
    if taken: print("  irq %-3d 取走 %d 次 ticks+%d 热点=%s" % (n, taken, ticks, hot))
print("总用时 %.0fs" % (time.time()-t_all))
