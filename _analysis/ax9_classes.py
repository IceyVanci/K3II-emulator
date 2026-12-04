import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
seg=IMG[0x020D1000-BASE:0x020E0000-BASE]
out=[]
for m in re.finditer(rb"[ -~]{6,}", seg):
    s=m.group().decode("ascii","replace")
    if re.fullmatch(r"\d{1,2}[A-Za-z_][A-Za-z0-9_]*", s):
        out.append((0x020D1000+m.start(), s))
print("class names (length-prefixed): %d" % len(out))
for a,s in out: print("   0x%08X  %s" % (a,s))
