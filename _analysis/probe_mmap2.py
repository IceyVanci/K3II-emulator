
import mmap, ctypes, time
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_PROT_ALL
from unicorn.arm_const import UC_ARM_REG_R0
m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
SIZE = 0x20000000
buf = mmap.mmap(-1, SIZE)
ptr = ctypes.cast(ctypes.c_char.from_buffer(buf), ctypes.c_void_p)
t=time.time()
m.mem_map_ptr(0x40000000, SIZE, UC_PROT_ALL, ptr)
print("map_ptr ok %.2fs" % (time.time()-t))
m.mem_write(0x40000000, b"\x01\x00\xa0\xe3" + b"\x00\x00\x80\xe5" + b"\x00\x00\x90\xe5")
t=time.time(); m.emu_start(0x40000000, 0, 0, 3)
print("exec ok %.3fs r0=%08X" % (time.time()-t, m.reg_read(UC_ARM_REG_R0)))
print("mem@0x40000000", bytes(m.mem_read(0x40000000,4)).hex())
# also confirm zero-initialised and writable at high offset
print("high off:", bytes(m.mem_read(0x40000000+0x1F000000, 4)).hex())
