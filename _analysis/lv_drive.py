
"""lv_drive.py —— 驱动 PENTAX K-3 II 实时取景/显示管线（分析侧工具，不改固件、不改 k3ii/）。

两种模式：
  --wake     只唤醒槽 68（它停在 LV 代码中间）
  --main     改任务保存帧，让任务从 LV 的真正入口 0x026743B0 开始跑（默认）
  --supply   外设寄存器"自动供位"：某外设地址第一次被读时置全 1
  --png      导出帧缓冲 512x368 到 _analysis/lv_drive_frame.png

确定性：同一参数连跑两次，指令数、显示控制器写次数、帧缓冲 SHA256 全部相同。
"""
import sys, collections, hashlib, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

IMG_PATH="_analysis/p0_image.bin"; CKPT="_checkpoints/boot.k3s"
LVS=0x41800000; SLOT=68; STUB=0x0F000FF0; STK=0x0F0007F0
TB=0x409F8008+SLOT*0xF0

def png(path,w,h,rows):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,2,0,0,0)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)
                          +chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))

def drive(n_ins=20_000_000, from_main=True, supply=False, want_png=False, verbose=True):
    img=open(IMG_PATH,"rb").read()
    c,_=S.restore(img,S.read(CKPT),mode="strict",with_devices=True)
    uc=c.mu
    def u32(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
        except Exception: return None
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS,b"\x00"*0x10000)
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry,args=(),limit=2_000_000):
        done={"ok":False}
        def p0(uc,address,size,user):
            if address==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
        uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args):
            uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        st=c.run(entry=entry,max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
        return done["ok"], st
    call(0x02662C04,[LVS],500_000)          # 绑定 LVS
    if from_main:
        sp=u32(TB+0xE0)
        uc.mem_write(sp,((LVS+0x14)&0xFFFFFFFF).to_bytes(4,"little"))   # r0 = LVS+0x14
        uc.mem_write(sp+0x54,(0x026743B0).to_bytes(4,"little"))          # PC = LV main
    ok,_=call(0x0213F068,[TB,0],300_000)    # 唤醒槽 68
    SAT=set(); K={0x02673390:"LV_init",0x026743B0:"lv_main",0x02672CE0:"ctor",
                  0x024F4D14:"upload",0x02673200:"alloc"}
    H=collections.Counter(); D=collections.Counter(); FB=collections.Counter()
    def onr(uc,access,address,size,value,user):
        if supply and 0x20000000<=address<0x30000000 and address not in SAT:
            SAT.add(address)
            try: uc.mem_write(address,b"\xff"*max(size,4))
            except Exception: pass
    def onw(uc,access,address,size,value,user):
        if 0x20800000<=address<0x20810000: D[(address,value)]+=1
        elif 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
    def p(uc,address,size,user):
        if address in K: H[K[address]]+=1
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
    c.timer_enable=True; c._stop_reason=""
    try:
        st=c.run(entry=pc0,max_ins=c.ins+n_ins); stop=st["stop_reason"]
    except Exception as e:
        stop="uc-error:"+type(e).__name__
    uc.hook_del(hh)
    fb_sha=hashlib.sha256(bytes(uc.mem_read(0x20A00000,512*368*4))).hexdigest()[:16]
    if verbose:
        print("唤醒=%s from_main=%s supply=%s -> stop=%s"%(ok,from_main,supply,stop))
        print("关键点:",dict(H))
        print("自动供位寄存器：%d"%len(SAT))
        print("显示控制器写：%d 次（%d 种）"%(sum(D.values()),len(D)))
        for (a,v),n in sorted(D.items()):
            print("   0x%08X <- 0x%08X x%d"%(a,v,n))
        print("帧缓冲写：%d 次（%d 页）  SHA256[:16]=%s"%(sum(FB.values()),len(FB),fb_sha))
    if want_png:
        W,H2=512,368; raw=bytes(uc.mem_read(0x20A00000,W*H2*4))
        rows=[]
        for y in range(H2):
            line=bytearray(); base=y*W*4
            for x in range(W):
                b0,b1,b2,_b3=raw[base+x*4:base+x*4+4]
                line+=bytes((b0,b1,b2))
            rows.append(bytes(line))
        png("_analysis/lv_drive_frame.png",W,H2,rows)
        print("已写 _analysis/lv_drive_frame.png")
    return {"stop":stop,"key":dict(H),"disp":sum(D.values()),"fb":sum(FB.values()),
            "fb_sha":fb_sha,"sat":len(SAT)}

if __name__=="__main__":
    n=20_000_000; kw=dict(from_main=True,supply=False,want_png=False)
    for a in sys.argv[1:]:
        if a=="--wake": kw["from_main"]=False
        elif a=="--main": kw["from_main"]=True
        elif a=="--supply": kw["supply"]=True
        elif a=="--png": kw["want_png"]=True
        elif a.isdigit(): n=int(a)
    r=drive(n,**kw)
    print("RESULT",{k:v for k,v in r.items() if k!="key"})
