import struct
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def dump(a, n, label=""):
    off=a-BASE
    print("--- %s 0x%08X ---" % (label,a))
    for k in range(0, n, 16):
        row = img[off+k:off+k+16]
        hx = " ".join("%02x"%b for b in row)
        asc = "".join(chr(b) if 32<=b<127 else "." for b in row)
        print("  %08X  %-47s %s" % (a+k, hx, asc))
dump(0x0275AC40, 0x60, "SendExtCSD_MMC")
print()
dump(0x0272F230, 0x60, "cmd13 isdio")
print()
dump(0x027314C0, 0x50, "SDIO Revision")
