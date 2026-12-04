
"""全镜像扫描 0x20800000-0x20830000 的设备字面量 = 显示控制器寄存器使用全图。"""
import struct, collections, json
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
LO,HI=0x20800000,0x20830000
sites=collections.defaultdict(list)
for o in range(0,N-3,4):
    v=struct.unpack_from("<I",IMG,o)[0]
    if LO<=v<HI: sites[v].append(BASE+o)
print("0x2080_0000-0x2082_FFFF 内被引用的寄存器: %d 个"%len(sites))
print("%-12s %-5s %s"%("地址","次数","引用位置(代码区)"))
rows=[]
for v in sorted(sites):
    ss=sites[v]
    regs=collections.Counter("0x%05X"%(s>>16) for s in ss)
    rows.append({"addr":"0x%08X"%v,"refs":len(ss),"code_regions":" ".join("0x%05X"%int(r,16) for r,_ in regs.most_common(4)),
                 "sites":["0x%08X"%s for s in ss[:4]]})
    print("%-12s %-5d %s"%(rows[-1]["addr"],rows[-1]["refs"],rows[-1]["code_regions"]))
json.dump(rows,open("_analysis/display_regs.json","w"),indent=0)
print("")
print("已保存 _analysis/display_regs.json")
