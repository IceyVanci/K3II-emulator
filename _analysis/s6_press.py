# -*- coding: utf-8 -*-
"""S-6：制造一次真正的「按下 → 松开」电平跳变，看任务槽 73（按键扫描任务）怎么反应。

实测：任务槽 73（任务体 0x02558024）每 tick 通过通用 GPIO 读助手
（0x02703BD4 / 0x02703BF0：ldr r1,[r0,#0x10] / ldr r1,[r1] / ldr r0,[r0,#0x24] / tst）读 0xD0002054。
按键是低有效，所以静态值 0 等于「全部按着」，不会产生跳变。
本脚本先把空闲电平设成「全部松开」(0xFFFFFFFF)，跑稳，再清掉某一位制造按下。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read(); snap = S.read(SNAP)
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
IDLE_REGS = (0xD0002054, 0xD000200C, 0xD0002044, 0xD0002008, 0xD0002010, 0xD0002014)

def dist(mu):
    c = collections.Counter()
    for s in range(NSLOT):
        try: c[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B,1)),"little")] += 1
        except Exception: break
    return dict(sorted(c.items()))

def trial(label, press_reg, press_mask):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    for a in IDLE_REGS:
        try: mu.mem_write(a, (0xFFFFFFFF).to_bytes(4, "little"))
        except Exception: pass
    cnt = collections.Counter()
    def on_w(u, access, address, size, value, user, c=cnt):
        if 0x20800000 <= address < 0x20830000: c["DPU"] += 1
        elif 0x20000000 <= address < 0x20300000: c["DISP"] += 1
        elif 0x20A00000 <= address < 0x20D00000: c["FB"] += 1
        elif 0x30000000 <= address < 0x40000000: c["IO300"] += 1
        elif 0xC0000000 <= address < 0xC0010000: c["IPCU"] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    # 第一阶段：空闲（全部松开）跑 300 万条
    cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    d_after_idle = dist(mu)
    cnt_idle = dict(cnt); cnt.clear()
    # 第二阶段：制造按下
    if press_reg is not None:
        try:
            cur = int.from_bytes(bytes(mu.mem_read(press_reg, 4)), "little")
            mu.mem_write(press_reg, (cur & ~press_mask).to_bytes(4, "little"))
        except Exception as e:
            print("  写失败 %s" % e)
    cpu._stop_reason = ""
    cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 5_000_000)
    mu.hook_del(hw)
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text(); break
    print("%-26s 空闲后TCB=%s 空闲段写=%s | 按下后TCB=%s 按下段写=%s 控制台=%r"
          % (label, d_after_idle, cnt_idle, dist(mu), dict(cnt), uart[:40]))

trial("不按键（对照）", None, 0)
trial("按 AF (0xD0002054.0)", 0xD0002054, 0x01)
trial("按 S2 (0xD0002054.1)", 0xD0002054, 0x02)
trial("按 S1 (0xD000200C.4)", 0xD000200C, 0x10)
trial("按 0xD0002044.5", 0xD0002044, 0x20)
trial("按 0xD0002044.6", 0xD0002044, 0x40)
trial("按 0xD0002044.7", 0xD0002044, 0x80)
