import json, re, collections
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
d=json.load(open("_analysis/p5_index.json")); adr=d["adr"]; lit=d["lit"]
for t in (0x0272F210,0x0272F1C4,0x0272F240,0x0271F29C,0x02731454,0x027597A2,0x027AA3DC,0x027A64FC):
    a=[s for s,x in adr if x==t]
    l=[s for s,r,v,tt in lit if v==t]
    print("target 0x%08X  ADR=%s  LDR=%s" % (t, ["%08X"%x for x in a], ["%08X"%x for x in l]))
print()
KW=["cmd","acmd","resp","response","argument","arg ","ocr","cid","csd","csd","rca","dsr","scr","extcsd","switch",
    "tuning","bus width","clock","crc","timeout","sector","lba","block","write protect","erase","trim","speed mode",
    "high speed","hs200","hs400","ddr mode","1bit","4bit","8bit","partition","boot area","rpmb"]
runs=[(BASE+m.start(), m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{5,}", img)]
low=[(a,s.lower()) for a,s in runs]
print("%-16s %6s %6s  %s" % ("keyword","runs","bytes","sample addresses"))
for k in KW:
    hits=[(a,s) for a,s in low if k in s]
    b=img.lower().count(k.encode())
    print("%-16s %6d %6d  %s" % (k, len(hits), b, " ".join("0x%08X"%a for a,s in hits[:3])))
