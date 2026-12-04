
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def dis(start, n=24):
    try:
        from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
    except Exception as e:
        print("no capstone:", e); return
    off = start - BASE
    code = img[off:off+n*4]
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for i in md.disasm(code, start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
print("== around 0x025439BC (caller of svc #6) ==")
dis(0x02543980, 32)
