
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UcError
import unicorn
print("unicorn", unicorn.__version__)
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
try:
    mu.mem_map(0, 0x1000)
    print("map 0 OK")
except UcError as e:
    print("map 0 FAIL", e)
try:
    mu.mem_write(0, b"\x11\x22\x33\x44")
    print("write 0 OK, read:", mu.mem_read(0, 4).hex())
except UcError as e:
    print("write 0 FAIL", e)
print("mem_regions:", [ (hex(a), hex(b)) for a,b,_ in mu.mem_regions() ])
