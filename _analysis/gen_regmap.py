
"""从 lv_supply_profile.json 生成成像区块寄存器地图（供下一步建模用）。"""
import sys, json, io, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d=json.load(io.open("_analysis/lv_supply_profile.json",encoding="utf-8"))
sat=d["sat"]
rows=[]
for a,(pc,size) in sat.items():
    rows.append((int(a,16),int(pc,16),int(size)))
rows.sort()
print("成像区块寄存器：%d 个"%len(rows))
lo=rows[0][0]; hi=rows[-1][0]
print("地址范围：0x%08X – 0x%08X"%(lo,hi))
print("")
# 按 0x100 分组
g=collections.Counter()
for a,pc,sz in rows: g[a>>8]+=1
print("按 256 字节分组的寄存器数（前 30 组）：")
for k,n in sorted(g.items())[:30]:
    print("   0x%08X–0x%08X : %d"%(k<<8,(k<<8)+0xFF,n))
print("")
# 按访问者的 PC 分组：能看出哪些驱动
pc_g=collections.Counter(pc for a,pc,sz in rows)
print("按访问 PC 分组（前 20）：")
for p,n in pc_g.most_common(20):
    print("   pc=0x%08X  访问 %d 个寄存器"%(p,n))
print("")
# 生成 markdown
out=["# PENTAX K-3 II 成像配置区块寄存器地图","",
     "来源：_analysis/lv_supply_profile.json（LV 路径里第一次被读到的 0x2000_0000 段寄存器）","",
     "共 **%d** 个寄存器，地址范围 **0x%08X – 0x%08X**。"%(len(rows),lo,hi),"",
     "## 按区块分布","",
     "| 区块 | 寄存器数 |","|---|---|"]
for k,n in sorted(g.items()):
    out.append("| 0x%08X–0x%08X | %d |"%(k<<8,(k<<8)+0xFF,n))
out += ["","## 按访问者分布（推断驱动归属）","",
        "| 访问 PC | 寄存器数 |","|---|---|"]
for p,n in pc_g.most_common(40):
    out.append("| 0x%08X | %d |"%(p,n))
out += ["","## 完整寄存器列表","",
        "| 地址 | 首次访问 PC | 宽度 |","|---|---|---|"]
for a,pc,sz in rows:
    out.append("| 0x%08X | 0x%08X | %d |"%(a,pc,sz))
io.open("_analysis/imaging_regmap.md","w",encoding="utf-8").write("\n".join(out)+"\n")
print("已写 _analysis/imaging_regmap.md")
