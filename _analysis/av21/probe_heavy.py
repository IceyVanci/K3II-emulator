"""Heavy emulation probe: how many first-chance AVs occur while generating lots of code?"""
import sys
import time

import veh
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9, UC_ARM_REG_R0


def run(nins, label=""):
    buf = (b"\x01\x00\x80\xe2" * nins)  # add r0, r0, #1
    page = (len(buf) + 0xFFF) & ~0xFFF
    t0 = time.time()
    with veh.VehProbe():
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
        a = len(veh.RECORDS)
        u.mem_map(0x02000000, page)
        b = len(veh.RECORDS)
        u.mem_write(0x02000000, buf)
        c = len(veh.RECORDS)
        u.emu_start(0x02000000, 0x02000000 + len(buf), 0, 0)
        d = len(veh.RECORDS)
        r0 = u.reg_read(UC_ARM_REG_R0)
        # details of AVs seen after mem_map
        late = list(veh.DETAILS[b:])
        rip_set = {}
        for x in late:
            path, base, rva = veh.module_for(x["rip"])
            key = "0x%x" % rva
            rip_set[key] = rip_set.get(key, 0) + 1
        print("%s nins=%d page=0x%x  AV: after_create=%d mem_map=%d mem_write=%d emu_start=%d  r0=0x%x  t=%.2fs" % (
            label, nins, page, a, b - a, c - b, d - c, r0, time.time() - t0))
        if late:
            print("    late AV rip rvas:", rip_set)
            for j, x in enumerate(late):
                r = x["regs"]
                path, base, rva = veh.module_for(x["rip"])
                fa = x["params"][1]
                print("    [%d] rip=+0x%x r10=0x%x r11=0x%x rdx=0x%x rsi=0x%x r8=0x%x r9=0x%x r15=0x%x fault=0x%x" % (
                    j, rva, r["r10"], r["r11"], r["rdx"], r["rsi"], r["r8"], r["r9"], r["r15"], fa))
                print("        at-fault VQ: " + x.get("vq_at_fault", ""))
                print("        after VQ:    " + veh.vq(fa))
                print("        stack: " + ", ".join("[%d]+0x%x(fn 0x%x)" % (i, rv, f) for i, rv, f in veh.stack_in_module(x)[:8]))
    return (a, b - a, c - b, d - c)


if __name__ == "__main__":
    print("START", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    for n in [int(x) for x in sys.argv[1:]] or [1000, 10000, 50000, 100000]:
        run(n)
    print("END", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
