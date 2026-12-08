
# -*- coding: utf-8 -*-
"""m14_r02b_chain —— R02（紧凑版）：固件画 1 个字形 -> 固件层上传 0x024F4D14 -> DPU 窗口，逐字核对。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from k3ii.host.display_bringup import DisplayBringup
from k3ii.host.fwtext import FirmwareText
from k3ii.devices.dpu import find_dpu, window_of

BASE=0x5A000000; STRIDE=96; SIZE=STRIDE*48*4      # 24x48 一个字形 = 96 字节/行
N=SIZE//32; M=2
off=[0x00000,0x02000,0x04000,0x08000,0x0C000,0x10000,0x14000,0x16000,0x17FFF]
A,B,C,D,E,X,DESC,STK = [BASE+o for o in (0x00000,0x02000,0x04000,0x08000,0x0C000,0x10000,0x14000,0x16000)]
STUB=BASE+0x17FF0

cpu,_=profiles.build("P-resume"); br=DisplayBringup(cpu); dpu=find_dpu(cpu); uc=cpu.mu
for area,ln in ((A,SIZE),(B,0x4000),(C,0x4000),(D,0x4000),(E,0x4000),(X,0x400),(DESC,0x100),(STK,0x800)):
    uc.mem_write(area, b"\x00"*ln)
ft=FirmwareText(cpu, base=BASE, stride=STRIDE, size=0x18000)
buf=ft.draw("A", 0, 0, lines=1, color=7, bg=0)
print("[1] 固件画 1 个字：非零像素 %d / %d" % (FirmwareText.stats(buf)["nonzero"], SIZE//4))

uc.mem_write(DESC, struct.pack("<10I", N, A, B, C, D, E, M, D, E, D))
uc.mem_write(DESC+0x28, struct.pack("<I", X))
dpu.reset()
ret=br.call(0x024F4D14, r0=DESC, limit=3_000_000)
dpu.finalize()
print("[2] layer_upload 返回 %r，frames=%d，hits=%d，capture=%d" %
      (ret, len(dpu.frames), dpu.hits, len(dpu.frames[0]["capture"])))
cap=dpu.frames[0]["capture"]
# 第一阶段每次迭代按 A(字) B(半字) C(字) 顺序各写一次 -> 取第 0,3,6,... 条即窗口 A
awin=[cap[i] for i in range(0, min(len(cap), 3*N*8), 3)]
print("[3] 窗口 A 条目 %d（期望 %d）" % (len(awin), N*8))
got=bytearray()
for e in awin:
    got += int(e[1]).to_bytes(4,"little")
same=sum(1 for i in range(0,min(len(got),SIZE),4) if got[i:i+4]==buf[i:i+4])
tot=min(len(got),SIZE)//4
print("[4] 与固件画出的缓冲逐字相同：%d / %d（%.1f%%）" % (same, tot, 100.0*same/tot))
print("    上传落点前 3 条：", [("0x%08X"%e[0], "0x%08X"%e[1]) for e in cap[:3]])
