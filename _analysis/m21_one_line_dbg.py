
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from k3ii.host.fwtext import FirmwareText
from k3ii.host.fwupload import FirmwareUpload
from k3ii.ui.fwmenu import MenuModel, render_page
cpu,_=profiles.build("P-resume")
d=FirmwareText(cpu, base=0x5B000000, stride=384, size=0x80000)
buf,rows=render_page(d, MenuModel(items=("CANCEL","ENTER")))
line0=buf[:384*48*4]
print("一行 %d 字节，N=%d，A/E 平面各写 %d 字节" % (len(line0), len(line0)//32, len(line0)//32*32))
u=FirmwareUpload(cpu)
i0=cpu.ins
res=u.push(0x5B000000, n_bytes=len(line0))
print("ret=%r 执行 %d 条 words=%d" % (res["ret"], cpu.ins-i0, len(res["words"])))
print("PC=0x%08X SP=0x%08X LR=0x%08X" % (cpu.mu.reg_read(UC_ARM_REG_PC), cpu.mu.reg_read(UC_ARM_REG_SP), cpu.mu.reg_read(UC_ARM_REG_LR)))
print("最后 8 PC：", " ".join("0x%08X"%a for a in list(cpu.tail_pc)[-8:]))
