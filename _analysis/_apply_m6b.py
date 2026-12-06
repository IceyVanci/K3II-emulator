import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sec = [
    "",
    "### 2.7.5 2026-12-06 19:10 追记：**上传全链已走通并出帧**，只剩「谁填描述符」",
    "",
    "| 环节 | 状态 | 证据 |",
    "|---|---|---|",
    "| 驱动上电 | ✅ 可用固件自己的 API 完成 | `init`/`claim`/`setmode(flag=1)`/`setlayers` 全返回 0；`state+0x0C` 由 setmode 第一参数决定（`0x024F348C`） |",
    "| 上传 | ✅ 走通 | 重放应用那次 `drv_upload` 返回 0，`layer_upload` 命中 1，`0x2080001C` 提交 1 次，DPU 捕获 1 帧 / 上传写 7,200 条 |",
    "| 出图 | ✅ | `_analysis/natural_frame.py` → `_analysis/frame_natural.png`（8192×256 灰度调试图） |",
    "| 描述符 | ❌ 仍为空 | 应用的对象 `0x40B6280C`：`+0x10 = -8`、宽 4；任务自己发起的 3 次上传全部停在校验 |",
    "| 帧内容 | ❌ 全 0 | 平面缓冲由 UI 绘制，UI 从未跑 |",
    "",
    "> 结论：屏幕目标从「链路未知」收敛为「**只缺应用层填描述符/绘制**」。",
    "> 那条链的调用者已经定位：`0x02795xxx`（C++ 包装）的 open/configure 被 `0x026261F8`、`0x02666C5C`、",
    "> `0x026262A0`、`0x02666CE4` 调用——下一步就是看这四个调用点各自的进入条件。",
    "",
]
body = chr(10).join(sec)
p = 'docs/PENTAX-K3II-缺失项总表-2026-12-05.md'
raw = io.open(p, encoding='utf-8').read()
io.open(p, 'w', encoding='utf-8', newline='').write(raw + body)
print('总表 -> %d 字节' % len((raw+body).encode('utf-8')))
