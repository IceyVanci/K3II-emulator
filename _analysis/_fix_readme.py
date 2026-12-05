# -*- coding: utf-8 -*-
import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
BT = chr(96)
p = 'README.md'
raw = io.open(p, encoding='utf-8').read()
ls = raw.split(chr(10))
assert ls[26].startswith('>   * 直接原因'), ls[26]
assert '没有 setter' in ls[27], ls[27]
new = [
 '>   * 直接原因（总表 D1–D4，**2026-12-05 晚修正**）：三个显示任务的句柄 105/106/107 整场**从未收到任何事件**；',
 '>     P-cold 全程显示控制器 ' + BT + '0x20800000–0x2082FFFF' + BT + ' **零读写**；强行唤醒 107 后 DPU kick',
 '>     （' + BT + '0x20800404' + BT + ' bit0 / ' + BT + '0x20800500' + BT + ' bit ' + BT + '0x200' + BT + '）**重试 674 次全失败**，提交寄存器 ' + BT + '0x2080001C' + BT + ' 写 0 次、frames 0。',
 '>     描述符 ' + BT + '+0x10 = -8' + BT + ' 已更正为**错误码哨兵**（由 ' + BT + '0x024F4AFC' + BT + '/' + BT + '0x024F4B08' + BT + ' 写回），**不是**「未算出的几何量」；',
 '>     「补几何字段」方向已被三例否证。详见 [方向评估 v8.0](docs/PENTAX-K3II-方向评估-v8.0-2026-12-05.md)。',
]
out = ls[:26] + new + ls[28:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(out))
print('ok bytes %d -> %d' % (len(raw.encode('utf-8')), len(chr(10).join(out).encode('utf-8'))))
