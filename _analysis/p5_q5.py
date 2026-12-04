import json, re, collections
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
bl=json.load(open("_analysis/p5_bl.json"))
tg=collections.Counter(t for a,t in bl)
print("=== BL targets inside 0x02151800..0x02151A40 (== likely function entries) ===")
for t in sorted(set(t for a,t in bl if 0x02151800<=t<=0x02151A40)):
    print("   target %08X  called %d times from %s" % (t, tg[t], ["%08X"%a for a,t2 in bl if t2==t][:5]))
print()
runs=[(BASE+m.start(), m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{6,}", img)]
print("=== strings containing Abort / DSP ===")
for a,s in runs:
    if "bort" in s or "DSP" in s:
        print("  0x%08X  %s" % (a,s[:110]))
