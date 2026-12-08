
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from k3ii.host.fwtext import FirmwareText
from k3ii.host.fwupload import FirmwareUpload
from k3ii.ui.fwmenu import MenuModel, render_page
cpu,_=profiles.build("P-resume")
d=FirmwareText(cpu, base=0x5B000000, stride=384, size=0x80000)
buf,rows=render_page(d, MenuModel(items=("CANCEL","ENTER")))
print("N=%d 缓冲=%d" % (len(buf)//32, len(buf)))
u=FirmwareUpload(cpu)
i0=cpu.ins
res=u.push(0x5B000000, n_bytes=len(buf), capture_limit=400000)
print("ret=%r 执行 %d 条 words=%d" % (res["ret"], cpu.ins-i0, len(res["words"])))
print("stop=%r pc=0x%08X" % (cpu._stop_reason, cpu.mu.reg_read(15) if False else 0))
from unicorn.arm_const import UC_ARM_REG_PC
print("pc=0x%08X" % (cpu.mu.reg_read(UC_ARM_REG_PC),))
print("最后 10 个 PC：", " ".join("0x%08X"%a for a in list(cpu.tail_pc)[-10:]))
print("LR=0x%08X SP=0x%08X" % (cpu.mu.reg_read(14), cpu.mu.reg_read(13)))
