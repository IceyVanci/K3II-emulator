import json, collections
BASE=0x02000000
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    if i<0 or i>=len(BIT)*8: return False
    return bool(BIT[i>>3] & (1<<(i&7)))
def count(lo,hi):
    n=0
    for a in range(lo,hi,4):
        if ex(a): n+=1
    return n
probes=[0x02545E80,0x02545EC0,0x0273D024,0x0273D02C,0x0272F178,0x0275AADC,0x0273134C,0x0271F214,
        0x028209FC,0x025C0540,0x025C053C,0x0273D120,0x0273D000,0x0272F248,0x0275AC64]
for p in probes:
    print("  %08X executed=%s" % (p, ex(p)))
print()
for lo,hi,label in [(0x0272F000,0x02732000,"isdio area"),(0x02731000,0x02738000,"SDIO info"),
                    (0x02739000,0x02744000,"0x02739-43"),(0x02753000,0x02763000,"0x02753-62"),
                    (0x02545000,0x02547000,"0x30018000 user")]:
    print("  %s %08X..%08X executed words=%d" % (label,lo,hi,count(lo,hi)))
print()
j=json.load(open("_analysis/p5_journal_blocks.json"))
print("journal blocks (addr block, count):")
for k,v in j[:40]: print("   %s  x%d" % (k,v))
