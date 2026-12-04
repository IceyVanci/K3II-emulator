
"""在 LV 驱动下，看显示图层链路是否被触达。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_LR,UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

IMG=open("_analysis/p0_image.bin","rb").read()
WATCH={
 0x024F3C20:"图层校验+编程DPU",
 0x024B70D4:"图层描述符构建",
 0x024B72B4:"调用图层校验",
 0x0279554C:"单层提交包装",
 0x02714D8C:"图层提交入口",
 0x02795324:"提交收尾",
 0x024F4044:"DPU 另一族",
 0x024F3100:"DPU 访问器",
}
HITS=collections.Counter()
FIRST={}
def on_code(uc,address,size,user):
    n=WATCH.get(address)
    if n:
        HITS[n]+=1
        if n not in FIRST:
            FIRST[n]=(c.ins, uc.reg_read(UC_ARM_REG_LR))
uc=None
try:
    from importlib import import_module
    sys.argv=["x","20000000"]
    import _analysis.lv_full as lv
except Exception as e:
    print("导入 lv_full 失败: %s"%e)
    raise SystemExit(0)
