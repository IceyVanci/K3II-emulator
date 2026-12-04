import json, re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
d=json.load(open("_analysis/p5_index.json")); adr=d["adr"]; lit=d["lit"]
am={}; lm={}
for s,t in adr: am.setdefault(t,[]).append(s)
for s,r,v,t in lit: lm.setdefault(v,[]).append(s)
targets={
 "SDIO Revision %02x":0x027314CC,
 "CCCR header":0x02731480,
 "SCR Register hdr":0x027597F4,
 "SCR_STRUCTURE":0x0275982C,
 "1bit bus width":0x02759960,
 "4bit bus width":0x0275998C,
 "CID Register hdr":0x02759B7C,
 "CSD Register hdr":0x02759EDC,
 "C_SIZE":0x0275A07C,
 "SendExtCSD_MMC Error!":0x0275AC64,
 "iSDIO_SendCommand Error":0x027597A2,
 "host:cmd/seq|card:cmd/seq":0x0272F210,
 "cmd13 failed! in isdio":0x0272F248,
 "PartitionOffsetHi":0x0271F328,
 "FATLength":0x0273B4 if False else 0x0271F3B4,
 "FAT12":0x02A79996,"FAT16":0x02A799A8,"FAT32":0x02A7999F,
 "exFat Format Parameters":0x029E3E10,
 "FLUCARD_for_PENTAX":0x02009088,
 "EyeFiCard_RecvResponse timed out":0x02E8CE3C,
 "DSP ADJ DAT CAMERA=>SD":0x02838894,
 "DSP ROM_STORE":0x02835B88,
 "UPDATING DSP FIRMWARE":0x0200F17E,
}
print("%-34s %-9s %-30s %-8s" % ("string","addr","ref sites (ADR / LDR)","executed?"))
for k,v in targets.items():
    a=am.get(v,[]); l=lm.get(v,[])
    alls=a+l
    e=any(ex(s) for s in alls)
    print("%-34s 0x%08X  ADR=%-4d LDR=%-4d %s   %s" % (k[:34], v, len(a), len(l),
        "YES" if e else "no ", " ".join("%08X"%s for s in (a+l)[:6])))
