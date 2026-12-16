import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE = 0x02000000
data = open(IMG,'rb').read()
def dis(start, end, mode='t', out=sys.stdout):
    off = start-BASE; code = data[off:off+(end-start)]
    m = CS_MODE_THUMB if mode=='t' else CS_MODE_ARM
    md = Cs(CS_ARCH_ARM, m | CS_MODE_LITTLE_ENDIAN)
    for i in md.disasm(code, start):
        out.write('%08X  %-8s %s\n' % (i.address, i.mnemonic, i.op_str))
if __name__ == '__main__':
    a = int(sys.argv[1], 16); b = int(sys.argv[2], 16)
    mode = sys.argv[3] if len(sys.argv)>3 else 't'
    dis(a, b, mode)
