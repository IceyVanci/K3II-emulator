
"""s3_pchist.py —— LV 闸门定位第 1 步：采集（不改 k3ii/、不改镜像）

在 lv_full.py 的驱动手法之上做**逐条**指令插桩（实测：真执行指令只有 ~47 万条，
c.ins 里 800 万+ 大部分是 WFI 快进「虚拟」出来的，所以逐条记录完全可行）。

产物：
  _analysis/s3_trace_<tag>.bin   逐条 (pc, sp, lr)  3×uint32
  _analysis/s3_meta_<tag>.json   阶段边界 / 事件 / 异常 / 内核写 / 停止寄存器
分析交给 s3_analyze.py。

用法：
  py _analysis/s3_pchist.py 20000000
  py _analysis/s3_pchist.py 60000000
  py _analysis/s3_pchist.py 20000000 --nosignal
  py _analysis/s3_pchist.py 20000000 --nodrive
"""
import sys, json, struct
from array import array
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
                               UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                               UC_ARM_REG_R12, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

BASE = 0x02000000
LVS = 0x41800000; FAKE_VT = 0x41900000; FAKE_STUB = 0x41920000
STUB = 0x0F000FF0; STK = 0x0F0007F0
LVS_OBJ = 0x40A02B28
SLOT = 68
TB = 0x409F8008 + SLOT * 0xF0
IMG = open("_analysis/p0_image.bin", "rb").read()
REGIDS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]

WATCH = {
    0x026743B0: "lv_main", 0x02673390: "LV_init", 0x02672CE0: "LV_ctor",
    0x02662C04: "LVS_bind", 0x026C391C: "wait_all_idle",
    0x0213F3D8: "K_block", 0x0213F0C8: "K_signal", 0x0213F068: "K_wake",
    0x021366E8: "K?021366E8", 0x02139BBC: "K?02139BBC",
    0x024E4D88: "getframe?", 0x0270BF34: "delay", 0x0271DC18: "pred_20005000",
    0x024C53B4: "pred_20000104", 0x02151A30: "idle_loop",
    0x0212AB04: "wait_wrapper", 0x02134474: "K_block2", 0x021521CC: "lv_entry_thunk",
}

def main(n=20_000_000, do_signal=True, do_drive=True, tag="p2", vt2=()):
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

    meta = {"tag": tag, "n": n, "drive": do_drive, "signal": do_signal, "vt2": list(vt2), "pc0": pc0,
            "calls": [], "marks": {}, "events": [], "intrs": [], "kwrites": []}

    def call(entry, args=(), limit=2_000_000, name=""):
        done = {"ok": False}
        def p0(u, a, s, user):
            if a == STUB: done["ok"] = True; unicorn.Uc.emu_stop(u)
        h = uc.hook_add(unicorn.UC_HOOK_CODE, p0)
        c._pending_irq = None; c._irq_due = False; c._due_irq = None; c._wfi_resume = None
        c.timer_enable = False; c.irq_period = 0
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0 | 0x80); uc.reg_write(UC_ARM_REG_LR, STUB)
        uc.reg_write(UC_ARM_REG_SP, STK)
        for i, a in enumerate(args): uc.reg_write(REGIDS[i], a)
        c.max_ins = c.ins + limit; c._stop_reason = ""
        st = c.run(entry=entry, max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP, 0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
        meta["calls"].append({"name": name, "entry": entry, "ok": done["ok"],
                              "stop": st["stop_reason"]})
        print("  call[%-12s] entry=%08X ok=%s stop=%s" % (name, entry, done["ok"], st["stop_reason"]))
        return done["ok"]

    if do_drive:
        call(0x02662C04, [LVS], 500_000, "bind")
        for off in range(0, 0x1000, 4): w32(FAKE_VT + off, FAKE_STUB)
        w32(LVS, FAKE_VT)
        sp = u32(TB + 0xE0); w32(sp, LVS + 0x14); w32(sp + 0x54, 0x026743B0)
        for off in vt2: w32(LVS + off, FAKE_VT)   # 第二/第 n 个内嵌对象的假虚表
        call(0x0213F068, [TB, 0], 300_000, "start")

    P = array('I'); SP = array('I'); LR = array('I')
    phase = [0]
    def hk(u, address, size, user):
        P.append(address); SP.append(u.reg_read(UC_ARM_REG_SP)); LR.append(u.reg_read(UC_ARM_REG_LR))
        w = WATCH.get(address)
        if w is not None and len(meta["events"]) < 200000:
            meta["events"].append([len(P) - 1, c.ins, phase[0], w, address,
                                   u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_R0),
                                   u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2),
                                   u.reg_read(UC_ARM_REG_R3)])
    def onintr(u, intno, user):
        if phase[0] == 0 or len(meta["intrs"]) > 20000: return
        meta["intrs"].append([len(P), c.ins, phase[0], intno, u.reg_read(UC_ARM_REG_PC),
                              u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_R0),
                              u.reg_read(UC_ARM_REG_R1)])
    def onwrite(u, access, address, size, value, user):
        if 0x409F0000 <= address < 0x40A10000 and len(meta["kwrites"]) < 20000:
            meta["kwrites"].append([len(P) - 1, phase[0], u.reg_read(UC_ARM_REG_PC),
                                    address, size, value or 0])
    SAT = set()
    def onr(u, access, address, size, value, user):
        if 0x20000000 <= address < 0x30000000 and address not in SAT:
            SAT.add(address)
            try: u.mem_write(address, b"\xff" * max(size, 4))
            except Exception: pass
    uc.hook_add(unicorn.UC_HOOK_CODE, hk)
    uc.hook_add(unicorn.UC_HOOK_INTR, onintr)
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, onwrite)
    uc.hook_add(unicorn.UC_HOOK_MEM_READ, onr)

    phase[0] = 1
    meta["marks"]["p1"] = 0
    c.timer_enable = True; c._stop_reason = ""
    st1 = c.run(entry=pc0, max_ins=c.ins + 8_000_000)
    meta["marks"]["p1_end"] = len(P); meta["stop1"] = st1["stop_reason"]
    h = u32(LVS_OBJ); tb_before = u8(TB + 0x3B)
    meta["lvobj0"] = h; meta["tb_before_p2"] = tb_before
    if do_drive and do_signal and h and h != LVS_OBJ:
        call(0x0213F0C8, [h, 0x00], 300_000, "signal")
    phase[0] = 2
    meta["marks"]["p2"] = len(P)
    c.timer_enable = True; c._stop_reason = ""
    try: st2 = c.run(entry=pc0, max_ins=c.ins + n)
    except Exception as e: st2 = {"stop_reason": "exc:" + type(e).__name__}
    meta["marks"]["p2_end"] = len(P); meta["stop2"] = st2["stop_reason"]
    regs = {}
    for name, rid in (("r0", UC_ARM_REG_R0), ("r1", UC_ARM_REG_R1), ("r2", UC_ARM_REG_R2),
                      ("r3", UC_ARM_REG_R3), ("r4", UC_ARM_REG_R4), ("r5", UC_ARM_REG_R5),
                      ("r6", UC_ARM_REG_R6), ("r7", UC_ARM_REG_R7), ("r8", UC_ARM_REG_R8),
                      ("r9", UC_ARM_REG_R9), ("r10", UC_ARM_REG_R10), ("r11", UC_ARM_REG_R11),
                      ("r12", UC_ARM_REG_R12), ("sp", UC_ARM_REG_SP), ("lr", UC_ARM_REG_LR),
                      ("pc", UC_ARM_REG_PC), ("cpsr", UC_ARM_REG_CPSR)):
        regs[name] = uc.reg_read(rid)
    meta["regs"] = regs
    try: meta["stack"] = bytes(uc.mem_read(regs["sp"], 0x200)).hex()
    except Exception: meta["stack"] = ""
    meta["tb_after"] = u8(TB + 0x3B); meta["sat"] = len(SAT)
    meta["wfi"] = c.wfi_count
    meta["exc"] = c.exc.summary()
    meta["irq"] = {"raised": c.irqs_raised, "taken": c.irqs_taken}
    meta["total"] = len(P)
    with open("_analysis/s3_trace_%s.bin" % tag, "wb") as f:
        f.write(P.tobytes()); f.write(SP.tobytes()); f.write(LR.tobytes())
    json.dump(meta, open("_analysis/s3_meta_%s.json" % tag, "w"), indent=1)
    print("truth: total=%d p1=%d p2=%d | stop1=%s stop2=%s"
          % (len(P), meta["marks"]["p1_end"], len(P) - meta["marks"]["p2"],
             st1["stop_reason"], st2["stop_reason"]))
    print("REGS:", " ".join("%s=%08X" % (k, v) for k, v in regs.items()))
    print("写出 _analysis/s3_trace_%s.bin / s3_meta_%s.json" % (tag, tag))

if __name__ == "__main__":
    n = 20_000_000; sig = True; drv = True; tg = None; vt2 = ()
    for a in sys.argv[1:]:
        if a.isdigit(): n = int(a)
        elif a == "--nosignal": sig = False
        elif a == "--nodrive": drv = False
        elif a.startswith("--tag="): tg = a.split("=")[1]
        elif a.startswith("--vt2="): vt2 = tuple(int(x, 0) for x in a.split("=", 1)[1].split(","))
    if tg is None: tg = "%d%s%s%s" % (n // 1_000_000, "" if sig else "_nosig", "" if drv else "_nodrive",
                                      ("_vt2_" + "_".join("%x" % v for v in vt2)) if vt2 else "")
    main(n, sig, drv, tg, vt2)
