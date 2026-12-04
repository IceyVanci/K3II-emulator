import sys, re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
words=["MENU","Cancel","OK","ISO","WB","AE-L","AF","Shutter","Aperture","Format","Playback","Delete","Reset","Image","Bright","Contrast","Language","Firmware","Version","Battery","Card","Live","View","Movie","White","Balance","Exposure","Focus","Drive","Mode"]
found={}
for w in words:
    hits=[]; i=IMG.find(w.encode("ascii"))
    while i>=0 and len(hits)<5:
        hits.append(BASE+i); i=IMG.find(w.encode("ascii"),i+1)
    if hits: found[w]=hits
print("ASCII UI-ish words found: %d / %d" % (len(found),len(words)))
for w,h in found.items(): print("   %-12s %s" % (w,[hex(x) for x in h]))
print("")
asc=re.findall(rb"[ -~]{8,}", IMG)
print("ASCII strings (>=8 chars): %d" % len(asc))
for s in asc[:25]: print("   %r" % s[:60])
