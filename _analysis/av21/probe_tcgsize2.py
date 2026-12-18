"""Step-by-step AV counts around ctl_get/set_tcg_buffer_size and mem_map."""
import sys
import time

import veh
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9, UC_ARM_REG_R0

ok_count = 0


def one(label, size=None, do_get=False, do_set=False, do_cpu=False, nins=2000):
    buf = b"\x01\x00\x80\xe2" * nins
    page = (len(buf) + 0xFFF) & ~0xFFF
    with veh.VehProbe():
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        c0 = len(veh.RECORDS)
        got = None
        err = None
        if do_set:
            try:
                u.ctl_set_tcg_buffer_size(size)
            except Exception as e:
                err = "set:" + repr(e)
        if do_cpu:
            try:
                u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
            except Exception as e:
                err = (err or "") + " cpu:" + repr(e)
        if do_get:
            try:
                got = u.ctl_get_tcg_buffer_size()
            except Exception as e:
                got = "get-err:" + repr(e)
        c1 = len(veh.RECORDS)
        map_ok = True
        map_err = None
        try:
            u.mem_map(0x02000000, page)
        except Exception as e:
            map_ok = False
            map_err = repr(e)
        c2 = len(veh.RECORDS)
        r0 = None
        emu_err = None
        if map_ok:
            try:
                u.mem_write(0x02000000, buf)
                u.emu_start(0x02000000, 0x02000000 + len(buf), 0, 0)
                r0 = u.reg_read(UC_ARM_REG_R0)
            except Exception as e:
                emu_err = repr(e)
        c3 = len(veh.RECORDS)
        allr = veh.DETAILS[:]
        def rvas(ds):
            out = []
            for d in ds:
                p, b, r = veh.module_for(d["rip"])
                out.append("0x%x" % r if r is not None else "?")
            return ",".join(out)
        print("%-26s set=%s get=%s cpu=%s | AV after_ctl=%d after_map=%d after_emu=%d | map_ok=%s emu_err=%s got=%s | rvas=%s" % (
            label, hex(size) if size is not None else "-", do_get, do_cpu, c1 - c0, c2 - c1, c3 - c2,
            map_ok, (emu_err or map_err or "-")[:80], hex(got) if isinstance(got, int) else got,
            rvas(allr)))
        if allr:
            print("      first at-fault VQ: " + allr[0].get("vq_at_fault", ""))
        global ok_count
        if map_ok and r0 == nins:
            ok_count += 1


if __name__ == "__main__":
    print("START", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    one("baseline-nothing")
    one("cpu_only", do_cpu=True)
    one("get_only", do_get=True)
    one("cpu+get", do_cpu=True, do_get=True)
    one("set_default", size=0x40000000, do_set=True)
    one("set_default+get", size=0x40000000, do_set=True, do_get=True)
    for sz in (0x100000, 0x400000, 0x800000, 0x1000000, 0x10000000):
        one("set_%s" % hex(sz), size=sz, do_set=True)
    print("ok_count", ok_count)
    print("END", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
