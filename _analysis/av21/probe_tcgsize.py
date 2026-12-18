"""Does UC_CTL_TCG_BUFFER_SIZE change the first-chance AV pattern? (call-side mitigation test)"""
import sys
import time

import veh
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9, UC_ARM_REG_R0


def one(size, nins=2000, pre_map_extra=False):
    buf = b"\x01\x00\x80\xe2" * nins
    page = (len(buf) + 0xFFF) & ~0xFFF
    with veh.VehProbe():
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        got = None
        err = None
        if size is not None:
            try:
                u.ctl_set_tcg_buffer_size(size)
            except Exception as e:
                err = repr(e)
            try:
                got = u.ctl_get_tcg_buffer_size()
            except Exception as e:
                got = "get-err:" + repr(e)
        if size is None:
            try:
                got = u.ctl_get_tcg_buffer_size()
            except Exception as e:
                got = "get-err:" + repr(e)
        a = len(veh.RECORDS)
        u.mem_map(0x02000000, page)
        b = len(veh.RECORDS)
        u.mem_write(0x02000000, buf)
        u.emu_start(0x02000000, 0x02000000 + len(buf), 0, 0)
        c = len(veh.RECORDS)
        r0 = u.reg_read(UC_ARM_REG_R0)
    late = veh.DETAILS[a:]
    vq = late[0].get("vq_at_fault", "") if late else ""
    rvas = []
    for d in late:
        p, base, rva = veh.module_for(d["rip"])
        rvas.append("0x%x" % rva)
    print("size=%s -> got=%s err=%s | AV mem_map=%d emu=%d r0=0x%x | rvas=%s | firstVQ=%s" % (
        hex(size) if size is not None else "default", hex(got) if isinstance(got, int) else got, err, b - a, c - b, r0, ",".join(rvas), vq))


if __name__ == "__main__":
    print("START", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    for size in [None, 0x100000, 0x200000, 0x400000, 0x800000, 0x1000000, 0x4000000, 0x10000000, 0x40000000]:
        one(size)
    print("END", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
