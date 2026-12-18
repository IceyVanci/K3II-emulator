"""One TCG-buffer-size variant per process (isolates state). argv[1]=size or 'default'."""
import sys
import time

import veh
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9, UC_ARM_REG_R0

arg = sys.argv[1] if len(sys.argv) > 1 else "default"
size = None if arg == "default" else int(arg, 0)
nins = 500
buf = b"\x01\x00\x80\xe2" * nins
page = (len(buf) + 0xFFF) & ~0xFFF
out = {"arg": arg}
with veh.VehProbe():
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    c0 = len(veh.RECORDS)
    if size is not None:
        try:
            u.ctl_set_tcg_buffer_size(size)
            out["set"] = "ok"
        except Exception as e:
            out["set"] = repr(e)
    try:
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
        out["cpu"] = "ok"
    except Exception as e:
        out["cpu"] = repr(e)
    c1 = len(veh.RECORDS)
    map_ok = True
    try:
        u.mem_map(0x02000000, page)
    except Exception as e:
        map_ok = False
        out["map_err"] = repr(e)
    c2 = len(veh.RECORDS)
    r0 = None
    if map_ok:
        try:
            u.mem_write(0x02000000, buf)
            u.emu_start(0x02000000, 0x02000000 + len(buf), 0, 0)
            r0 = u.reg_read(UC_ARM_REG_R0)
        except Exception as e:
            out["emu_err"] = repr(e)
    c3 = len(veh.RECORDS)
    try:
        out["get_after"] = hex(u.ctl_get_tcg_buffer_size())
    except Exception as e:
        out["get_after"] = repr(e)
    out["av"] = {"after_create": c0, "after_ctl": c1 - c0, "after_map": c2 - c1, "after_emu": c3 - c2}
    out["map_ok"] = map_ok
    out["r0"] = r0
    out["rvas"] = []
    for d in veh.DETAILS:
        p, b, r = veh.module_for(d["rip"])
        out["rvas"].append("0x%x" % r if r is not None else "?")
    out["vq_first"] = veh.DETAILS[0].get("vq_at_fault", "") if veh.DETAILS else ""
print(out)
