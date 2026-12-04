# -*- coding: utf-8 -*-
"""T-5：在批量启动那 5 个 tick 里抓 84 个任务的「任务表」。
   每行：槽 / 创建者返回地址 / 调用时 tcb+0x0C / +0x40 / +0x4C / +0x54 / +0x58 / +0x70
        / 初始栈里的镜像地址（= 候选任务体入口）
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_R0
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, "p0_image.bin"), "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True); cpu.timer_enable = True
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
START = 0x02136664
IMG_LO, IMG_HI = 0x02000000, 0x03010000
rows = []
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return None
def u8(a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
def on_start(u, address, size, user):
    tcb = u.reg_read(UC_ARM_REG_R0)
    if not (TB <= tcb < TB + 96 * ST): return
    slot = (tcb - TB) // ST
    if slot * ST != tcb - TB: return
    sp = u32(tcb + 0xE0)
    cands = []
    if sp and 0x40000000 <= sp < 0x40C00000:
        for k in range(0, 0x80, 4):
            v = u32(sp + k)
            if v is not None and IMG_LO <= v < IMG_HI:
                cands.append((k, v))
    rows.append(dict(slot=slot, ins=cpu.ins, t=cpu.timer_ticks, lr=u.reg_read(UC_ARM_REG_LR),
                     arg=u32(tcb + 0x0C), disp=u32(tcb + 0x40), wait=u32(tcb + 0x4C),
                     mask=u32(tcb + 0x54), mode=u32(tcb + 0x58), fn=u32(tcb + 0x70),
                     sp=sp, cands=cands[:4]))
mu.hook_add(UC_HOOK_CODE, on_start, begin=START, end=START + 4)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("抓到 %d 次 0x02136664 调用；tick 范围 %s..%s"
      % (len(rows), min(r["t"] for r in rows) if rows else "-", max(r["t"] for r in rows) if rows else "-"))
bycaller = collections.Counter(r["lr"] for r in rows)
print("调用者分布: %s" % {hex(k): v for k, v in bycaller.items()})
print()
print("槽  tick   创建者       arg        disp       wait       mask       mode  fn        候选任务体")
for r in rows:
    cand = ",".join("+%02X:0x%08X" % c for c in r["cands"]) or "-"
    print("%2d  %5d  0x%08X  0x%08X  0x%08X  0x%08X  0x%08X  %d  0x%08X  %s"
          % (r["slot"], r["t"], r["lr"], r["arg"], r["disp"], r["wait"], r["mask"],
             r["mode"], r["fn"], cand))
