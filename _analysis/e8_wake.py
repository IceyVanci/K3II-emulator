# -*- coding: utf-8 -*-
"""E-8：逐个把阻塞任务「唤醒」一次（修正版）。

E-1/E-1b 的失败原因搞清楚了：陷阱地址 0x3F7FF000 在 A9 的内存图里根本没映射，
所以「make_ready 没返回」其实是陷阱页没映射导致的假象。实测 make_ready 是**正常返回的**。

本脚本：
  1) 从检查点恢复
  2) 存全寄存器 -> LR=陷阱(DRAM 里已映射的一页, 内容是死循环) -> R0=tcb -> PC=make_ready
  3) 陷阱钩子命中即停，恢复寄存器
  4) 打开定时器跑 800K 条，统计外设写
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR, UC_ARM_REG_R0
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
MAKE_READY = 0x0213F008
SENT = 0x40BFF000
REGIDS = list(range(UC_ARM_REG_R0, UC_ARM_REG_R0 + 13)) + [UC_ARM_REG_SP, UC_ARM_REG_LR]
data = open(IMG, "rb").read(); snap = S.read(SNAP)
RUN = 800_000

def z(a):
    if 0x20800000 <= a < 0x20830000: return "DPU"
    if 0x20000000 <= a < 0x20040000: return "DISP"
    if 0x20A00000 <= a < 0x20D00000: return "FB"
    if 0x30000000 <= a < 0x40000000: return "IO300"
    if 0xD0000000 <= a < 0xE0000000: return "IO_D00"
    if 0xF8000000 <= a < 0xFC000000: return "IO_F8"
    if 0xFFF00000 <= a < 0xFFFF0000: return "IO_FFF"
    if 0xC0000000 <= a < 0xC0010000: return "IPCU"
    return "其他"

rows = []
t_all = time.time()
for slot in list(range(NSLOT)) + [-1]:
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, "little"))
    tag = "基线" if slot < 0 else "槽%2d" % slot
    if slot >= 0:
        t = TB + slot*ST
        if int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little") != 2: continue
        saved = {r: mu.reg_read(r) for r in REGIDS}
        hit = [False]
        def trap(u, address, size, user):
            hit[0] = True; u.emu_stop()
        ht = mu.hook_add(UC_HOOK_CODE, trap, begin=SENT, end=SENT + 4)
        mu.reg_write(UC_ARM_REG_LR, SENT)
        mu.reg_write(UC_ARM_REG_R0, t)
        cpu._stop_reason = ""
        try: cpu.run(entry=MAKE_READY, max_ins=cpu.ins + 400)
        except Exception: pass
        mu.hook_del(ht)
        for r, v in saved.items():
            try: mu.reg_write(r, v)
            except Exception: pass
        if not hit[0]:
            rows.append((slot, "make_ready没返回", None, None)); continue
    w = collections.Counter(); ad = collections.Counter()
    def on_w(u, access, address, size, value, user, ww=w, aa=ad):
        ww[z(address)] += 1; aa[address] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + RUN)
    except Exception: cpu._stop_reason = "异常"
    mu.hook_del(hw)
    st = int.from_bytes(bytes(mu.mem_read(TB+slot*ST+0x3B,1)),"little") if slot >= 0 else -1
    rows.append((slot, cpu._stop_reason, st, dict(w), dict(ad), cpu.timer_ticks))
    print("%s 终态=0x%02X stop=%-18s %s 顶=%s t=%d (%.0fs)"
          % (tag, st & 0xFF, cpu._stop_reason, dict(w.most_common(5)),
             ["0x%08X:%d" % x for x in ad.most_common(3)], cpu.timer_ticks, time.time()-t_all), flush=True)

print()
print("== 汇总：唤醒后碰过 DPU/显示/帧缓冲 的任务 ==")
found = False
for r in rows:
    if r[0] < 0: continue
    if len(r) < 6: print("  槽%2d %s" % (r[0], r[1])); continue
    w = r[3]
    if w.get("DPU") or w.get("DISP") or w.get("FB"):
        found = True
        print("  槽%2d DPU=%d DISP=%d FB=%d 顶=%s" % (r[0], w.get("DPU",0), w.get("DISP",0), w.get("FB",0),
              ["0x%08X:%d" % x for x in sorted(r[4].items(), key=lambda kv:-kv[1])[:5]]))
if not found: print("  （没有）")
print()
for r in rows:
    if r[0] < 0 and len(r) >= 6:
        print("基线（不唤醒）：%s 顶=%s" % (dict(collections.Counter(r[3]).most_common(6)),
              ["0x%08X:%d" % x for x in sorted(r[4].items(), key=lambda kv:-kv[1])[:5]]))
print("总用时 %.0fs" % (time.time()-t_all))
