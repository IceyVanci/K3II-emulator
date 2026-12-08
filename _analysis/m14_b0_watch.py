
# -*- coding: utf-8 -*-
"""m14_b0_watch：在检查点续跑窗口里监视 10 个「关键站点」是否被执行。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
import profiles

WATCH = {
    0x0282AC54: "draw_string(фirm glyph text)",
    0x0282A940: "glyph_blit",
    0x025C97BC: "draw_string caller A",
    0x0269F4DC: "draw_string caller B",
    0x0283EE6C: "draw_string caller C",
    0x02862900: "draw_string caller D",
    0x02752FA4: "present shell",
    0x02752074: "present body",
    0x02795764: "commit wrapper",
    0x024B73C0: "api_upload",
    0x024F41A8: "drv_upload",
    0x024F4ABC: "pump",
    0x0209C02C: "key poll",
    0x0209C720: "keypad collapse",
}

N = int(sys.argv[1]) if len(sys.argv) > 1 else 60_000_000
cpu, prof = profiles.build("P-resume")
print("起点 ins=%d ticks=%d （%s）" % (cpu.ins, cpu.timer_ticks, prof["note"]))

hits = {a: [0, None] for a in WATCH}

def mk(addr):
    def cb(uc, address, size, user):
        h = hits[addr]
        h[0] += 1
        if h[1] is None: h[1] = cpu.ins
    return cb

for addr in WATCH:
    cpu.mu.hook_add(UC_HOOK_CODE, mk(addr), begin=addr, end=addr)

target = cpu.ins + N
entry = cpu.mu.reg_read(UC_ARM_REG_PC)
cpu._stop_reason = ""
guard = 0
try:
    while cpu.ins < target and guard < 200:
        guard += 1
        cpu._stop_reason = ""
        cpu.run(entry=entry, max_ins=target)
        entry = cpu.mu.reg_read(UC_ARM_REG_PC)
        if cpu._stop_reason in ("uc-error", "strict-unknown-access", "strict-noexec"):
            break
except Exception as e:
    print("运行异常：%r" % (e,))

print("窗口：%d 条指令（跑到 ins=%d，ticks=%d，stop=%s）"
      % (cpu.ins - (target - N), cpu.ins, cpu.timer_ticks, cpu._stop_reason or "max-ins"))
print()
print("%-28s %-10s %s" % ("站点", "命中", "首次 ins"))
for addr, name in WATCH.items():
    c, first = hits[addr]
    print("%-28s %-10d %s" % ("0x%08X %s" % (addr, name), c, first if first is not None else "-"))
