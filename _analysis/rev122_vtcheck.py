
"""0x02024308 及其 4 个调用者是否出现在 vtable 里？（那就是「谁该调它」的答案）"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
import struct
TARGETS={0x02024308:"按键链入口",0x020245E8:"调用者1",0x020255B4:"调用者2",
         0x020256B0:"调用者3",0x02025DB0:"调用者4",0x0209C720:"按键服务层"}
# 先在 vtable 表文件里找
txt=open("_analysis/_vtablemap.md",encoding="utf-8",errors="replace").read()
for a,lbl in TARGETS.items():
    hexs="0x%08X"%a
    hit=hexs in txt
    print("%-12s 0x%08X  在 vtable 表里: %s"%(lbl,a,"**是**" if hit else "否"))
print("")
# 全镜像搜指针（指向这些函数的字面量）
for a,lbl in TARGETS.items():
    pat=struct.pack("<I",a); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    print("%-12s 0x%08X  指针引用 %d: %s"%(lbl,a,len(out),[("0x%08X"%x) for x in out[:6]]))
