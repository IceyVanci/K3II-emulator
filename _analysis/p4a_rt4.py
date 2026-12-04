
import sys, collections, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

state = {"done": False}

def dump(uc, tag):
    print("---- dump @ %s (ins %d) ----" % (tag, cpu.ins))
    for a in (0x404A7A8C, 0x40308320, 0x40308324, 0x40308328, 0x40308020, 0x403080F4, 0x403080F8, 0x404A45AC, 0x404A7A90):
        v = rd32(uc, a)
        print("   [%08X] = %s" % (a, "-" if v is None else "%08X" % v))
    tbl = rd32(uc, 0x404A7A8C)
    if tbl:
        for i in range(0, 28):
            print("   vec[%2d] @ %08X = %s" % (i, tbl+i*4, "-" if rd32(uc,tbl+i*4) is None else "%08X"%rd32(uc,tbl+i*4)))

def h(uc, addr, size, user):
    if not state["done"] and cpu.ins > 700000:
        state["done"] = True
        dump(uc, "first ins>700000")

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x026EFC74, end=0x026EFC74)
st = cpu.run(max_ins=714500)
print("stopped:", st["instructions"], st["pc"], st["stop_reason"])
dump(cpu.mu, "end")
