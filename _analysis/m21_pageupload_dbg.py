
# -*- coding: utf-8 -*-
"""m21_pageupload_dbg —— 整页上传时 DPU 捕获为什么只有 21k 条。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from k3ii.devices.dpu import find_dpu
from k3ii.host.fwtext import FirmwareText
from k3ii.host.fwupload import FirmwareUpload
from k3ii.ui.fwmenu import MenuModel, render_page

cpu,_=profiles.build("P-resume")
drawer=FirmwareText(cpu, base=0x5B000000, stride=384, size=0x80000)
buf,rows=render_page(drawer, MenuModel(items=("CANCEL","ENTER")))
print("页：%d 行，缓冲 %d 字节（N=%d，窗口A 条目应为 %d）" % (len(rows), len(buf), len(buf)//32, len(buf)//32*8))
dpu=find_dpu(cpu)
print("捕获前：max_capture=%d frames=%d capture=%d" % (dpu.max_capture, len(dpu.frames), len(dpu.capture)))
res=FirmwareUpload(cpu).push(0x5B000000, n_bytes=len(buf), capture_limit=400_000)
print("捕获后：max_capture=%d frames=%d capture=%d dropped=%d hits=%d"
      % (dpu.max_capture, len(dpu.frames), len(dpu.capture), dpu.dropped, dpu.hits))
print("frames[0].capture=%d words=%d" % (len(dpu.frames[0]["capture"]) if dpu.frames else -1, len(res["words"])))
print("窗口写次数：", {("0x%X"%(dpu.base+k)): v for k,v in list(dpu.window_counts(0).items())[:6]})
