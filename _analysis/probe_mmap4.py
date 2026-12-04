
import mmap, ctypes, time
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_PROT_ALL
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
SIZE = 0x20000000
buf = mmap.mmap(-1, SIZE); arr = (ctypes.c_char * SIZE).from_buffer(buf)
m.mem_map_ptr(0x40000000, SIZE, UC_PROT_ALL, ctypes.addressof(arr))
m.mem_write(0x40100000, b"\xAA" * 16)
print("host rw ok:", bytes(m.mem_read(0x40100000, 16)).hex())
# guest code: ldr r0,[pc,#8] ; str r0,[pc,#8] ; nop... use literal pool
# 0x40000000: e59f0008  ldr r0,[pc,#8]   -> 0x40000010
# 0x40000004: e58f0008  str r0,[pc,#8]   -> 0x40000014
# 0x40000008: e1a01000  mov r1,r0
# 0x4000000C: e1a01000  mov r1,r0
# 0x40000010: 12345678
# 0x40000014: 00000000
code = bytes.fromhex("08009fe508008fe50010a0e10010a0e1") + bytes.fromhex("78563412") + b"\x00\x00\x00\x00"
m.mem_write(0x40000000, code)
m.emu_start(0x40000000, 0, 0, 4)
print("guest str ok:", bytes(m.mem_read(0x40000014, 4)).hex(), "r0=%08X" % m.reg_read(UC_ARM_REG_R0))
