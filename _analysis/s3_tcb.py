
"""s3_tcb.py —— 任务表快照：每个 TCB 的状态/等待对象/保存的 SP 与保存帧。

在 lv_full 的驱动流程里，于 4 个时刻转储内核 TCB 表（0x409F8008 起，槽宽 0xF0）：
  基线(restore 后) / 驱动 start 之后 / phase1 结束 / 发信号之后 / phase2 结束
不改 k3ii/、不改镜像。
"""
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
LVS = 0x41800000; FAKE_VT = 0x41900000; FAKE_STUB = 0x41920000
STUB = 0x0F000FF0; STK = 0x0F0007F0
LVS_OBJ = 0x40A02B28
TCB0 = 0x409F8008; SLOTW = 0xF0; NSLOT = 0x60
IMG = open("_analysis/p0_image.bin", "rb").read()
MD = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis1(a):
    off = a - BASE
    if off < 0 or off + 4 > len(IMG): return "<%08X>" % a
    o = ["%08X %s %s" % (i.address, i.mnemonic, i.op_str) for i in MD.disasm(IMG[off:off+4], a)]
    return o[0] if o else "<undecodable>"

def main(n=20_000_000):
    c, _ = S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc = c.mu
    def u32(a):
        try: return int.from_bytes(bytes(uc.mem_read(a, 4)), "little")
        except Exception: return None
    def u8(a):
        try: return int.from_bytes(bytes(uc.mem_read(a, 1)), "little")
        except Exception: return None
    def w32(a, v): uc.mem_write(a, (v & 0xFFFFFFFF).to_bytes(4, "little"))
    for base, size in ((0x0F000000, 0x1000), (0x41900000, 0x1000), (0x41920000, 0x1000)):
        try: uc.mem_read(base, 4)
        except Exception: uc.mem_map(base, size)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS, b"\x00" * 0x10000)
    uc.mem_write(FAKE_VT, b"\x00" * 0x1000); uc.mem_write(FAKE_STUB, b"\x00" * 0x1000)
    w32(FAKE_STUB, 0xE3A00000); w32(FAKE_STUB + 4, 0xE12FFF1E)
    pc0 = uc.reg_read(UC_ARM_REG_PC); cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry, args=(), limit=2_000_000, name=""):
        done = {"ok": False}
        def p0(u, a, s, user):
            if a == STUB: done["ok"] = True; unicorn.Uc.emu_stop(u)
        h = uc.hook_add(unicorn.UC_HOOK_CODE, p0)
        c._pending_irq = None; c._irq_due = False; c._due_irq = None; c._wfi_resume = None
        c.timer_enable = False; c.irq_period = 0
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0 | 0x80); uc.reg_write(UC_ARM_REG_LR, STUB)
        uc.reg_write(UC_ARM_REG_SP, STK)
        for i, a in enumerate(args): uc.reg_write([UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3][i], a)
        c.max_ins = c.ins + limit; c._stop_reason = ""
        st = c.run(entry=entry, max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP, 0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
        print("  call[%-8s] ok=%s stop=%s" % (name, done["ok"], st["stop_reason"]))
        return done["ok"]

    def dump(label):
        print("\n===== TCB 表 @ %s =====" % label)
        print("槽  状态 优先 等待对象   保存SP     保存帧前12字(pc/lr/... 自 sp+0x54 起是 pc)")
        for s in range(NSLOT):
            tb = TCB0 + s * SLOTW
            st = u8(tb + 0x3B)
            if st is None: continue
            pri = u8(tb + 0x3A)
            wait = u32(tb + 0x4C)
            sp = u32(tb + 0xE0)
            if st == 0 and (wait in (0, None)) and (sp in (0, None)):
                continue
            frame = ""
            if sp:
                try:
                    ws = [int.from_bytes(bytes(uc.mem_read(sp + 4 * k, 4)), "little") for k in range(16)]
                    frame = " ".join("%08X" % w for w in ws)
                except Exception:
                    frame = "<unreadable>"
            pcsave = None
            if sp:
                pcsave = u32(sp + 0x54)
            print("  %-3d %-4s 0x%02X  %08X  %08X  pc_save=%s  %s" % (
                s, st, pri or 0, wait or 0, sp or 0,
                ("%08X" % pcsave) if pcsave is not None else "-", frame))
            if sp and pcsave:
                print("        pc_save 指令: %s" % dis1(pcsave))

    dump("restore 基线")
    if True:
        call(0x02662C04, [LVS], 500_000, "bind")
        for off in range(0, 0x1000, 4): w32(FAKE_VT + off, FAKE_STUB)
        w32(LVS, FAKE_VT)
        sp = u32(TCB0 + 68 * SLOTW + 0xE0); w32(sp, LVS + 0x14); w32(sp + 0x54, 0x026743B0)
        call(0x0213F068, [TCB0 + 68 * SLOTW, 0], 300_000, "start")
    dump("start 之后")
    SAT = set()
    def onr(u, access, address, size, value, user):
        if 0x20000000 <= address < 0x30000000 and address not in SAT:
            SAT.add(address)
            try: u.mem_write(address, b"\xff" * max(size, 4))
            except Exception: pass
    uc.hook_add(unicorn.UC_HOOK_MEM_READ, onr)
    c.timer_enable = True; c._stop_reason = ""
    st = c.run(entry=pc0, max_ins=c.ins + 8_000_000)
    print("\nphase1 stop=%s" % st["stop_reason"])
    dump("phase1 结束")
    h = u32(LVS_OBJ)
    print("\n0x40A02B28 对象: [0]=%s [4]=%s [0x10]=%s" % (
        ("%08X" % (u32(LVS_OBJ) or 0)), ("%08X" % (u32(LVS_OBJ + 4) or 0)),
        ("%08X" % (u32(LVS_OBJ + 0x10) or 0))))
    if h and h != LVS_OBJ: call(0x0213F0C8, [h, 0x00], 300_000, "signal")
    dump("发信号之后")
    c.timer_enable = True; c._stop_reason = ""
    try: st2 = c.run(entry=pc0, max_ins=c.ins + n)
    except Exception as e: st2 = {"stop_reason": "exc:" + type(e).__name__}
    print("\nphase2 stop=%s" % st2["stop_reason"])
    dump("phase2 结束")

if __name__ == "__main__":
    n = 20_000_000
    for a in sys.argv[1:]:
        if a.isdigit(): n = int(a)
    main(n)
