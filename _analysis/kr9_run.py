
import sys, time, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin","rb").read()
PORT_FNS = {0x025186FC:"getc",0x02518734:"xfer",0x025188D0:"read_reg",0x02518934:"clr_bits",
            0x02518B10:"set_bits",0x025189A8:"probe",0x025184F8:"ctor",0x02518698:"close",
            0x025190C4:"?",0x02519124:"?",0x025192C4:"?",0x02518864:"reset"}

def run(label, inject):
    c = Cpu(IMG, mode="strict", with_devices=True)
    uc = c.mu
    usio=[d for d in c.router.devices if getattr(d,"name","")=="usio"][0]
    ev=[]; mm=[]; this_seen=[]
    dumped=set()
    def mem_read(uc, access, address, size, value, user):
        if 0x30080000 <= address < 0x30080020:
            lr=uc.reg_read(UC_ARM_REG_LR)
            if len(mm)<40: mm.append((c.ins,address,size,uc.reg_read(UC_ARM_REG_PC),lr))
        if inject is not None and address==0x30080013:
            uc.mem_write(0x30080014, bytes([inject & 0xFF, 0]))
            cur=int.from_bytes(bytes(uc.mem_read(0x30080013,1)),"little")
            uc.mem_write(0x30080013, bytes([cur|0x04]))
    def code(uc, address, size, user):
        name = PORT_FNS.get(address)
        if name is None: return
        r=[uc.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        lr=uc.reg_read(UC_ARM_REG_LR); sp=uc.reg_read(UC_ARM_REG_SP)
        ev.append((c.ins,address,name,lr,r[0],r[1],r[2],r[3]))
        th=r[0]
        if th and th not in this_seen: this_seen.append(th)
        if name=="getc" and th not in dumped:
            dumped.add(th)
            d={"this":th,"chan":None,"chan_fields":{},"obj_3c60":None}
            try:
                chan=int.from_bytes(bytes(uc.mem_read(th+0x18,4)),"little")
                d["chan"]=chan
                for off in (0x18,0x1c,0x20,0x24,0x28,0x2c,0x30,0x34,0x38,0x44,0xc8):
                    try: d["chan_fields"][hex(off)]="0x%08X"%int.from_bytes(bytes(uc.mem_read(chan+off,4)),"little")
                    except Exception: d["chan_fields"][hex(off)]="?"
                d["obj_3c60"]=bytes(uc.mem_read(th+0x38,0x28)).hex()
            except Exception as e:
                d["err"]=str(e)
            ev.append(("DUMP", d))
    uc.hook_add(unicorn.UC_HOOK_CODE, code, begin=0x02518000, end=0x02519800)
    uc.hook_add(unicorn.UC_HOOK_MEM_READ, mem_read)
    c.timer_enable = True
    t0=time.time()
    st = c.run(max_ins=16_300_000)
    dur=time.time()-t0
    print("### %s  (inject=%s)  %.1fs  stop=%s ins=%d console_len=%d" % (label, hex(inject) if inject is not None else "无", dur, st["stop_reason"], st["instructions"], len(usio.get_text())))
    print("  控制台: %r" % usio.get_text()[-260:])
    print("  USIO 前 40 次 0x30080000 段读:")
    for it in mm[:40]: print("     ins=%-10d addr=0x%08X size=%d pc=0x%08X lr=0x%08X"%it)
    print("  port 方法调用 %d 次:"%len([e for e in ev if e[0]!="DUMP"]))
    for e in ev[:70]:
        if e[0]=="DUMP":
            print("  DUMP %s"%json.dumps(e[1],ensure_ascii=False))
        else:
            print("     ins=%-10d pc=0x%08X %-9s lr=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X"%e)
    print("")
    return usio.get_text()

run("基线(无注入)", None)
run("注入 0xA5", 0xA5)
