
import os, re
files=[
 (r"_research\k3ii_fw\fwdc230b.bin","K-3 II"),
 (r"_research\k1II_ext\k1II_v251_fwdc240b.bin","K-1 II"),
 (r"_research\p645z_decoded.bin","645Z"),
 (r"_research\px_fw\fwdc224b.bin","PX(fwdc224b)"),
 (r"_research\k3III_ext\k3III_v220_fwdc233b.bin","K-3 III"),
]
kws=[b"BALANCE",b"BRACKETING",b"HIGHLIGHT",b"SLIDESHOW",b"Protect",b"White Balance",
     b"Image Quality",b"Custom Image",b"Digital Filter",b"HDR",b"Pixel Shift"]
print("%-14s %-10s %s"%("机型","大小MB","关键词命中"))
for p,name in files:
    if not os.path.exists(p):
        print("%-14s 缺失"%name); continue
    d=open(p,"rb").read()
    hits={}
    for k in kws:
        n=d.count(k)
        if n: hits[k.decode()]=n
    ss=re.findall(rb"[ -~]{8,}",d)
    print("%-14s %-10.2f 串%d条/%.1f%%  %s"%(name,len(d)/1048576.0,len(ss),
        100.0*sum(len(x) for x in ss)/len(d), hits if hits else "（无）"))
