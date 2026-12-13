
import capstone, pathlib, struct
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
BASE = 0x02000000
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
def dis(a, n):
    off = a - BASE
    raw = img[off:off+n*4]
    print("---- 0x%08X ----" % a)
    for i in md.disasm(raw, a):
        print("  0x%08X  %-8s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
dis(0x02027560, 48)
dis(0x020B5278, 24)
dis(0x020B1EDC, 16)
dis(0x020B3068, 20)
