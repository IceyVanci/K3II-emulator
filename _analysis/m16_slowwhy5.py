
# -*- coding: utf-8 -*-
"""m16_slowwhy5 —— 推进之后 draw() 跑到哪儿去了：记录 PC 直方图，看是否卡在某个循环。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import unicorn, profiles
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.host.fwtext import FirmwareText

def run_draw(machine, tag):
    ft=FirmwareText(machine, stride=384, size=0x80000)
    uc=machine.mu
    stub=ft.base+ft.stub_off
    hist=collections.Counter(); first=[]
    def cb(u, addr, size, user):
        hist[addr]+=1
        if len(first)<10: first.append(addr)
    h=uc.hook_add(unicorn.UC_HOOK_CODE, cb)
    i0=machine.ins
    buf=ft.draw("SHARPNESS", 0, 0, lines=1)
    n=machine.ins-i0
    uc.hook_del(h)
    print("%s：执行 %d 条；首个 PC=%s" % (tag, n, " ".join("0x%08X"%a for a in first[:6])))
    print("   最热 6 个 PC：", " ".join("0x%08X×%d"%(a,c) for a,c in hist.most_common(6)))
    print("   返桩命中 %d 次" % hist.get(stub,0))

cpu,_=profiles.build("P-resume")
cpu._stop_reason=""
cpu.resume(cpu.ins + 25_000)
run_draw(cpu, "推进后 draw")
