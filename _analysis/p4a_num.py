
M = 0xFFFFFFFF
base = 0x02173958
for cls in (0x28, 0x4D, 0x70):
    code = 0x80000000 | (cls << 16) | 0x0400
    r1 = code
    r3 = r1 >> 16
    if r1 & 0x80000000: r3 |= 0xFFFF0000
    eff = (base + ((r3 << 2) & M)) & M
    print("class %02X code %08X  asr=%08X  eff=%08X  table_entry(0x02153958+%02X*4)=%08X" % (
        cls, code, r3, eff, cls, 0x02153958 + cls*4))
print()
print("bound check: 0xFFFF8070 as signed =", (0xFFFF8070 - (1<<32)))
print("class 0x70 ->", (0xFFFF8070 - (1<<32)), " class 0x71 ->", (0xFFFF8071 - (1<<32)))
print()
print("region 2 pool:", hex(0x40B1E000), "..", hex(0x40B1E000+0x00800000))
print("allocated in experiment 0x40B20968 inside region 2:", 0x40B1E000 <= 0x40B20968 < 0x40B1E000+0x800000)
