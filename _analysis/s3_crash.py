
"""s3_crash.py —— 停止点/崩溃点的现场取证：
  * 在 0x027A27D0(blx r3) 命中时转储寄存器与被调对象链
  * 转储 LV 第二次让出后到崩溃之间的任务切换
  * 记录 PC < 0x02000000 的瞬间
不改 k3ii/、不改镜像。
"""
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
                               UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                               UC_ARM_REG_R12, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
LVS = 0x41800000; FAKE_VT = 0x41900000; FAKE_STUB = 0x41920000
STUB = 0x0F000FF0; STK = 0x0F0007F0
LVS_OBJ = 0x40A02B28
IMG = open("_analysis/p0_image.bin", "rb").read()
MD = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis1(a, n=1):
    off = a - BASE
    if off < 0 or off + 4*n > len(IMG): return "<%08X 非镜像>" % a
    o = ["%08X  %-7s %s" % (i.address, i.mnemonic, i.op_str) for i in MD.disasm(IMG[off:off+4*n], a)]
    return "\n     ".join(o) if o else "<%08X 不可解码>" % a

def main(n=20_000_000, sig=True):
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
    call(0x02662C04, [LVS], 500_000, "bind")
    for off in range(0, 0x1000, 4): w32(FAKE_VT + off, FAKE_STUB)
    w32(LVS, FAKE_VT)
    tb = 0x409F8008 + 68 * 0xF0
    sp = u32(tb + 0xE0); w32(sp, LVS + 0x14); w32(sp + 0x54, 0x026743B0)
    call(0x0213F068, [tb, 0], 300_000, "start")
    SAT = set()
    def onr(u, access, address, size, value, user):
        if 0x20000000 <= address < 0x30000000 and address not in SAT:
            SAT.add(address)
            try: u.mem_write(address, b"\xff" * max(size, 4))
            except Exception: pass
    uc.hook_add(unicorn.UC_HOOK_MEM_READ, onr)
    c.timer_enable = True; c._stop_reason = ""
    st = c.run(entry=pc0, max_ins=c.ins + 8_000_000)
    print("phase1 stop=%s" % st["stop_reason"])
    h = u32(LVS_OBJ)
    if sig and h and h != LVS_OBJ: call(0x0213F0C8, [h, 0x00], 300_000, "signal")

    CRASH = 0x027A27D0
    state = {"hit": False, "low": []}
    def forensics(u, address, size, user):
        if address == CRASH and not state["hit"]:
            state["hit"] = True
            r = {k: u.reg_read(v) for k, v in (("r0", UC_ARM_REG_R0), ("r1", UC_ARM_REG_R1),
                 ("r2", UC_ARM_REG_R2), ("r3", UC_ARM_REG_R3), ("r4", UC_ARM_REG_R4),
                 ("r5", UC_ARM_REG_R5), ("r12", UC_ARM_REG_R12), ("sp", UC_ARM_REG_SP),
                 ("lr", UC_ARM_REG_LR), ("cpsr", UC_ARM_REG_CPSR))}
            r4 = r["r4"]; r5 = r["r5"]
            obj = u32(r4 + 0x18)
            vt = u32(obj) if obj else None
            slot2 = u32(vt + 8) if vt else None
            print("\n=== 崩溃现场 0x%08X blx r3 ===" % CRASH)
            print("   寄存器:", " ".join("%s=%08X" % (k, v) for k, v in r.items()))
            print("   r4=0x%08X [r4+0x18]=obj=0x%s" % (r4, ("%08X" % obj) if obj else "读不到"))
            if obj:
                print("   obj 前 0x40 字节:")
                try:
                    b = bytes(u.mem_read(obj, 0x40))
                    for i in range(0, 0x40, 16):
                        print("     %08X: %s" % (obj + i, " ".join("%08X" % int.from_bytes(b[i+j:i+j+4], "little") for j in range(0, 16, 4))))
                except Exception as e: print("     读不到:", e)
            if vt:
                print("   obj->vtable = 0x%08X ; vtable[0..7]:" % vt)
                try:
                    b = bytes(u.mem_read(vt, 0x20))
                    print("     " + " ".join("%08X" % int.from_bytes(b[i:i+4], "little") for i in range(0, 0x20, 4)))
                except Exception as e: print("     读不到:", e)
            print("   vtable[2] (+8) = %s   <<< blx r3 用的就是它" % (("%08X" % slot2) if slot2 is not None else "读不到"))
            print("   r5=0x%08X  r12=0x%08X" % (r5, r["r12"]))
            # 相关对象
            for a in (r4, r5):
                print("   对象 0x%08X 前 8 字:" % a, ["%08X" % (u32(a + 4*k) or 0) for k in range(8)])
        if address < 0x02000000 and len(state["low"]) < 8:
            state["low"].append((address, u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_SP)))
    uc.hook_add(unicorn.UC_HOOK_CODE, forensics)
    c.timer_enable = True; c._stop_reason = ""
    try: st2 = c.run(entry=pc0, max_ins=c.ins + n)
    except Exception as e: st2 = {"stop_reason": "exc:" + type(e).__name__}
    print("\nphase2 stop=%s  crash_hit=%s  low_pc=%s" % (st2["stop_reason"], state["hit"], state["low"]))
    print("\n=== 相关函数反汇编 ===")
    for a, cnt in ((0x027A272C, 12), (0x027A2760, 12), (0x027A2790, 14), (0x02134474, 16),
                   (0x0212AA90, 20), (0x0213F20C, 20), (0x0212AB04, 16)):
        print("\n-- %08X --\n     %s" % (a, dis1(a, cnt)))

if __name__ == "__main__":
    n = 20_000_000; sig = True
    for a in sys.argv[1:]:
        if a.isdigit(): n = int(a)
        elif a == "--nosignal": sig = False
    main(n, sig)
