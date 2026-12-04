
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x025CCC70-BASE:0x025CCD00-BASE]),0x025CCC70):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("=== 0x025CCC70..0x025CCD00（访问 0x2010xxxx 的代码）===")
print("\n".join(o))
print("")
# 板级里谁覆盖 0x20100000
import json
b=json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))
for dev in b["devices"]:
    base=int(dev["base"],16); size=int(dev["size"],16)
    if base<=0x20101110<base+size:
        print("0x20101110 落在设备 %s  base=0x%08X size=0x%X driver=%s"%(dev.get("name"),base,size,dev.get("driver")))
