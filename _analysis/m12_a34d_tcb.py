# -*- coding: utf-8 -*-
# M12-A34d：tap 前后 TCB 状态对比（看是谁把显示任务弄醒了/挪走了）
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
TB, ST = 0x409F8008, 0xF0
def dump(m, tag):
    u = m.mu
    def u32(a):
        try: return int.from_bytes(bytes(u.mem_read(a,4)),'little')
        except Exception: return None
    def u8(a):
        try: return int.from_bytes(bytes(u.mem_read(a,1)),'little')
        except Exception: return None
    print(tag)
    for slot in (64,65,66,67,68):
        b = TB + slot*ST
        print('  slot=%d id=%s st=%s wait=%s mask=%s sp=%s' % (slot,
              u32(b+0x08), u8(b+0x3B), u32(b+0x4C) and '%08X'%u32(b+0x4C),
              u32(b+0x54) and '%08X'%u32(b+0x54), u32(b+0xE0) and '%08X'%u32(b+0xE0)))
s = EmulatorSession().start()
try:
    s.boot('checkpoint')
    dump(s.machine(), '--- tap 前 ---')
    InputBridge(s).tap('KEY91', 2)
    dump(s.machine(), '--- tap 后 ---')
finally:
    s.close()
