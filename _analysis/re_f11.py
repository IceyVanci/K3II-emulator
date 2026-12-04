
import json, collections
G=json.load(open('_analysis/re_f5_groups.json',encoding='utf-8'))
groups={int(k,16):v for k,v in G.items()}
preds=[0x024C49D0,0x024C51D0,0x024C52C8,0x024C53B4,0x024C6870,0x024C6CF4,0x024C6F74,0x024C73F8,
 0x024C7588,0x024C9F70,0x024E4D68,0x024E51B8,0x024E550C,0x024E5B28,0x024E6224,0x024E65A4,
 0x024E6744,0x024E6C00,0x024E720C,0x024E7870,0x0252CB58,0x0252CE08,0x0252D8C8,0x0252DBAC,
 0x0252DC8C,0x02545A38,0x0254D030,0x0254D98C,0x0254DCEC,0x0254E1F8,0x025501E4,0x0271DC18,0x0273F828]
print("pred     -> 推断 busy 寄存器(base+0)   证据(邻近 setter 组)")
for p in preds:
    best=None
    for e,v in groups.items():
        if abs(e-p)>0x120: continue
        for a in v["acc"]:
            if a["disp"] is None: continue
            off=a["disp"]
            for reg in v["addrs"]:
                base=reg-off
                cand=(abs(e-p),base,e,reg,off)
                if best is None or cand[0]<best[0]: best=cand
    if best:
        print("  %08X -> base %08X   (setter %08X regs %08X off %#x, d=%#x)"%(p,best[1],best[2],best[3],best[4],best[0]))
    else:
        print("  %08X -> ?"%p)
