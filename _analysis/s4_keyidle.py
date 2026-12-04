# -*- coding: utf-8 -*-
"""S-4：按键寄存器的「空闲电平」到底该是多少？

实测稳态每 2 百万条读 0xD0002054 共 40 次、每次都是 0。而按键是**低有效**：
固件的读助手 0x0202C88C 是 tst mask,value / moveq 1（位为 0 -> 判定为「按下」）。
也就是说：影子设备默认返回 0，等于告诉固件「所有键一直按着」。
本脚本对比三种空闲电平下系统的行为。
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
REGS = {"0xD0002054(AF/S2)": 0xD0002054, "0xD000200C(S1)": 0xD000200C,
        "0xD0002004(组选)": 0xD0002004, "0xD0002044": 0xD0002044,
        "0xD0002008": 0xD0002008, "0xD0002000": 0xD0002000}

def dist(mu):
    c = collections.Counter()
    for s in range(NSLOT):
        try: c[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B,1)),"little")] += 1
        except Exception: break
    return dict(sorted(c.items()))

for label, preset in (("不动（影子默认 0）", None),
                      ("全部写 0xFFFFFFFF（全部松开）", 0xFFFFFFFF),
                      ("只把 0xD0002054 写 0xFFFFFFFF", "only2054")):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    if preset is not None:
        for name, a in REGS.items():
            if preset == "only2054" and a != 0xD0002054: continue
            try: mu.mem_write(a, (0xFFFFFFFF).to_bytes(4, "little"))
            except Exception as e: print("  写不了 0x%08X: %s" % (a, e))
    cnt = collections.Counter()
    def on_w(u, access, address, size, value, user, c=cnt):
        if 0x20800000 <= address < 0x20830000: c["DPU"] += 1
        elif 0x20000000 <= address < 0x20300000: c["DISP"] += 1
        elif 0x20A00000 <= address < 0x20D00000: c["FB"] += 1
        elif 0x30000000 <= address < 0x40000000: c["IO300"] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.timer_enable = True
    t0 = cpu.ins
    cpu._stop_reason = ""
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=t0 + 5_000_000)
    except Exception as e: cpu._stop_reason = "异常:" + str(e)[:30]
    mu.hook_del(hw)
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text(); break
    print("%-28s 前进=%d ticks=%d stop=%-18s %s TCB=%s 控制台=%r"
          % (label, cpu.ins-t0, cpu.timer_ticks, cpu._stop_reason, dict(cnt),
             dist(mu), uart[:40]))
