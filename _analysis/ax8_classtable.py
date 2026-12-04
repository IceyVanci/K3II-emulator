import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
seg=IMG[0x020D0000-BASE:0x020E0000-BASE]
names=[]
for m in re.finditer(rb"[ -~]{4,}", seg):
    s=m.group().decode("ascii","replace")
    names.append((0x020D0000+m.start(), s))
print("strings in 0x020D0000..0x020E0000: %d" % len(names))
for a,s in names[:120]:
    print("   0x%08X  %s" % (a,s))
