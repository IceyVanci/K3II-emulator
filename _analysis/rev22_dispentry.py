
"""lv_full.py —— 把 LV 驱动到「读成像寄存器、申请图像缓冲」的可复现脚本。

本脚本封装了三件事（全部走固件自己的机制，不改镜像）：
  1. 改槽 68 的任务保存帧，让它从 LV 真正入口 0x026743B0 开始跑；
  2. 用内核原语 0x0213F0C8(TCB,0) 给同步对象 0x40A02B28 发信号（摘链+置就绪+写返回码）；
  3. 给 LVS 装一张「全部返回 0」的假虚表（桩 0x41920000，表 0x41900000）。

用法：
  py _analysis/lv_full.py                 默认：假虚表 + 信号 + 30M
  py _analysis/lv_full.py 60000000        指定指令数
  --nosupply                              不对外设自动供位
  --png                                   导出帧缓冲
"""
import sys, collections, hashlib, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
LVS_OBJ=0x40A02B28

def png(path,w,h,rows):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,2,0,0,0)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)
                          +chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))

def drive(n=30_000_000, supply=True, want_png=False):
    IMG=open("_analysis/p0_image.bin","rb").read()
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    def u32(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
        except Exception: return None
    def u8(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
        except Exception: return None
    def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
    for base,size in ((0x0F000000,0x1000),(0x41900000,0x1000),(0x41920000,0x1000)):
        try: uc.mem_read(base,4)
        except Exception: uc.mem_map(base,size)
    uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS,b"\x00"*0x10000)
    uc.mem_write(FAKE_VT,b"\x00"*0x1000)
    uc.mem_write(FAKE_STUB,b"\x00"*0x1000)
    w32(FAKE_STUB,0xE3A00000); w32(FAKE_STUB+4,0xE12FFF1E)
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry,args=(),limit=2_000_000):
        done={"ok":False}
        def p0(uc,a,s,user):
            if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        c.run(entry=entry,max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
        return done["ok"]
    TB=0x409F8008+68*0xF0
    call(0x02662C04,[LVS],500_000)                    # 绑定 LVS 子对象
    for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
    w32(LVS,FAKE_VT)                                  # [LVS+0] = 假虚表
    sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
    call(0x0213F068,[TB,0],300_000)                   # 从 LV 入口启动
    SAT=set(); D=collections.Counter(); LAY=collections.Counter(); FB=collections.Counter()
    def onr(uc,access,address,size,value,user):
        if supply and 0x20000000<=address<0x30000000 and address not in SAT:
            SAT.add(address)
            try: uc.mem_write(address,b"\xff"*max(size,4))
            except Exception: pass
    def onw(uc,access,address,size,value,user):
        if 0x20800000<=address<0x20830000: D[(address,value)]+=1
        if 0x404A7900<=address<0x404A7980: LAY[(address,value)]+=1
        if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    K={0x02673390:"LV_init",0x026743B0:"lv_main",0x02672CE0:"ctor",0x024E4D88:"取帧",
   0x024F3C20:"图层校验+编程DPU", 0x024B70D4:"图层描述符构建", 0x024B72B4:"调用图层校验",
   0x0279554C:"单层提交包装", 0x02714D8C:"图层提交入口", 0x02795324:"提交收尾",
   0x024F4044:"DPU族2", 0x024F3100:"DPU访问器", 0x026C2550:"显示入口",
   0x0213F3D8:"内核阻塞", 0x0213F068:"make-ready", 0x0213F0C8:"make-ready+ret",
   0x021365E0:"上下文切换"}
    H=collections.Counter()
    TRACE={"on":False,"n":0,"log":[]}
    def p(uc,address,size,user):
        if address in K: H[K[address]]+=1
        if TRACE["on"] and TRACE["n"]<400:
            TRACE["n"]+=1
            try: TRACE["log"].append((address, uc.reg_read(UC_ARM_REG_LR)))
            except Exception: pass
        if address==0x026C2550: TRACE["on"]=True
    hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
    c.timer_enable=True; c._stop_reason=""
    try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
    except Exception: pass
    h=u32(LVS_OBJ)
    if h and h!=LVS_OBJ: call(0x0213F0C8,[h,0x00],300_000)
    c.timer_enable=True; c._stop_reason=""
    try: st=c.run(entry=pc0,max_ins=c.ins+n); stop=st["stop_reason"]
    except Exception as e: stop="uc-error:"+type(e).__name__
    uc.hook_del(hh)
    fb=hashlib.sha256(bytes(uc.mem_read(0x20A00000,512*368*4))).hexdigest()[:16]
    print("stop=%s"%stop)
    if TRACE["log"]:
        print("显示入口 0x026C2550 之后 %d 条："%len(TRACE["log"]))
        seen=set()
        for a,l in TRACE["log"][:200]:
            print("   pc=0x%08X lr=0x%08X"%(a,l))
    print("关键点:",dict(H))
    for k,v in sorted(H.items()): print("   %-22s x%d"%(k,v))
    print("成像寄存器被读：%d  显示控制器写：%d  层表写：%d  帧缓冲写：%d"%(
        len(SAT),sum(D.values()),sum(LAY.values()),sum(FB.values())))
    for (a,v),n in sorted(D.items())[:10]: print("   显示 0x%08X <- 0x%08X x%d"%(a,v,n))
    for (a,v),n in sorted(LAY.items())[:10]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
    for pg,n in sorted(FB.items())[:10]: print("   帧缓冲页 0x%05X000 x%d"%(pg,n))
    print("槽68 状态=%s  主帧缓冲 SHA256[:16]=%s"%(u8(TB+0x3B),fb))
    if want_png:
        W,Hh=512,368; raw=bytes(uc.mem_read(0x20A00000,W*Hh*4))
        rows=[]
        for y in range(Hh):
            line=bytearray(); base=y*W*4
            for x in range(W):
                b0,b1,b2,_=raw[base+x*4:base+x*4+4]
                line+=bytes((b0,b1,b2))
            rows.append(bytes(line))
        png("_analysis/lv_full_frame.png",W,Hh,rows)
        print("已写 _analysis/lv_full_frame.png")
    return {"stop":stop,"sat":len(SAT),"disp":sum(D.values()),"lay":sum(LAY.values()),"fb":sum(FB.values())}

if __name__=="__main__":
    n=30_000_000; sup=True; p=False
    for a in sys.argv[1:]:
        if a=="--nosupply": sup=False
        elif a=="--png": p=True
        elif a.isdigit(): n=int(a)
    drive(n,sup,p)