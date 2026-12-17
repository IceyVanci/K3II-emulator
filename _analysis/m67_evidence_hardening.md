# m67：验证/门禁硬化（skip 真断言、字体条件、AV 计数、AST 检查）（2026-12-18 03:22–03:26 本机）

> 依据：独立审计 D4 / R7 / D6 / §5.2；计划 v20.0 A3。

## 1. skip 测试改为真断言（`tests/test_host_fwstate.py`）

- 原：`test_key_status_is_written_by_firmware_fold` 按 AF（0xA0）后 `collapse(3)`；mode 3 只读资源 0x42=S1，`before==after` → `pytest.skip`。**测试从未断言**。
- 改：press **S1** → `collapse(3)` → 断言 `byte5.bit4` 1→0，且其余位不变（mode 3 只改 bit4）；删 skip。
- 实测（03:23）：`pytest tests/test_host_fwstate.py -q -rs` → **7 passed in 1.97 s**（原 6 passed,1 skipped）；`before=0xff after=0xef, other bits same True`。
- 结果：全量 `532 passed / 0 skipped`（待 m67 全量 gate 结果补此报告；此时 pytest collect 532）。
- 边界：AF 经 mode 3 写 byte5.bit0 仍不成立（AF 不在 mode3 快路径）；本测试不再声称覆盖 AF。

## 2. 缺字体条件化（`tests/test_ui_realscreen.py::test_wrap_label_keeps_full_manual_names_within_cell`）

- 原断言在 WINDIR 无字体时 `102.0 <= 100` 失败（1 failed, 24 passed）。
- 改：只在 `getattr(f7, "path", None)` 是 str（真 Windows 字体路径；Pillow 12 fallback 是 BytesIO）时断言 100px；fallback 不拿 Windows 版式当通过。
- 实测：正常字体 27 passed（2.30 s）；WINDIR 指向不存在目录 27 passed（2.28 s，不再 failed）。**降级仍是降级**：该环境不验证 100px 版式，已在报告/审计 R7 写明。
- **m70（12-18 04:0x，review N-1）后记**：不再静默 PASS —— fallback 时 `pytest.skip("无 Windows 字体（fallback）；Control Panel 100px 版式未验证")`；（m70 时点 27 条）无字体 26 passed,1 skipped；正常字体 27 passed。m73 后 28 条：无字体 25 passed,3 skipped；正常 28 passed。`m70` 报告见 `_analysis/m70_evidence_seeds.md`。

## 3. `check_all.py` 成功时打印 AV 计数（D6）

- 新增 `count_av_noise(text)`（count `Windows fatal exception: access violation`）；pytest 成功时也打：`pytest AV 噪声（...）：N 行`；不参与通过判定。
- 单测式验证：`count_av_noise` 示例返回 2；`py_compile` 通过。全量 gate 日志（`_analysis/m67_gate_full_532.txt`）应含该行；结果见文末追加。

## 4. AST 级 import 检查（`test_realscreen_does_not_touch_machine`）

- 原：字符串切片（machine 只查一段）。
- 改：`ast.parse` 汇总 Import/ImportFrom 顶层模块 → 断言 `mods <= {PIL,math,os,pathlib,sys}` 且不含 `unicorn/machine/k3ii`；保留原文案检查。
- 实测现 imports 与预期一致，realscreen 27 passed。

## 5. 验证

```text
pytest tests/test_host_fwstate.py -q -rs → 7 passed (1.97 s)
pytest tests/test_ui_realscreen.py -q → 27 passed (2.30 s)
WINDIR=<no-font> pytest tests/test_ui_realscreen.py -q → 27 passed (2.28 s)   [原 1 failed,24 passed]
pytest --collect-only → 532 tests collected
sandbox_gate.py --fast → exit 0, 41.9 s (verify_all 26.1 / verify_lv 14.4 / consistency 1.4; pytest SKIP)
```

## 6. 文件 / 后续

- `tests/test_host_fwstate.py`、`tests/test_ui_realscreen.py`、`_analysis/check_all.py`；文档：审计文档 D4/C04/测试数/头部、README/入口 skip 词。
- **m67 全量 gate（03:25–03:33）**：pytest **532 passed, 0 skipped, 1 warning in 453.73 s**（455.1 s）；`verify_all` 23.2 s、`verify_lv` 12.4 s、`consistency` 1.0 s → 四项 **491.6 s**，exit 0；**AV 噪声 148 行**（check_all 成功时新打印的计数）。日志 `_analysis/m67_gate_full_532.txt`（UTF-16）。
- 后续：A4 实点 → A5 soak e63 → A6 复核收口。
