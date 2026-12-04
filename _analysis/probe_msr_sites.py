
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def is_msr_reg(w):
    return (w & 0x0FB0FFF0) == 0x0120F000
def is_msr_imm(w):
    return (w & 0x0FB0F000) == 0x0320F000
reg_sites = []; imm_sites = []
for off in range(0, len(img)-4, 4):
    w = struct.unpack_from("<I", img, off)[0]
    if is_msr_reg(w): reg_sites.append((BASE+off, w))
    elif is_msr_imm(w): imm_sites.append((BASE+off, w))
print("msr reg-form sites:", len(reg_sites))
print("msr imm-form sites:", len(imm_sites))
print("first 10 reg:", [("%08X"%a, "%08X"%w) for a,w in reg_sites[:10]])
# the one we care about
tgt = 0x02151EE4
w = struct.unpack_from("<I", img, tgt-BASE)[0]
print("0x02151EE4 = %08X  reg-form=%s imm-form=%s mask=%X rm=r%d" % (w, is_msr_reg(w), is_msr_imm(w), (w>>16)&0xF, w&0xF))
