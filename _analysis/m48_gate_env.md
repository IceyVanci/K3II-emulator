# m48-G1：沙箱垫片入库 + 全量 510 门禁记录（2026-12-17 02:49–03:01 本机）

> 依据：`docs/PENTAX-K3II-自主长程计划-v18.0-2026-12-17.md` §5 P0 / §7.1；执行窗口 T0 = 02:49:57（本机 `Get-Date`）。
> 状态：G1 达成（全量 510 首次干净 passed；垫片入库、可复跑）。

## 0. 一句话

把 m46 遗留在 gitignored `_analysis/refs/sandbox_site/` 的沙箱垫片复制进 **入库** 的 `_analysis/sandbox_shim/`，加 `_analysis/sandbox_gate.py` 一条命令启动器；实测全量 **510 collected → 509 passed, 1 skipped in 378.69 s**，`check_all` 不 --fast **四项全通过 418.5 s**（02:56:56）；同环境 `verify_evening` **9 段 16 项全 OK**、`m41_doc_audit` 0 未解释、`selfcheck` 4 源全 OK、`run_demo --fast` exit 0。

## 1. 为什么需要垫片（不是仓库缺陷）

- 本会话 file policy = **workspace-write**。在该 DSH Windows 沙箱里，Python 3.13 的 `os.mkdir(path, mode=0o700)` 建出的目录连创建进程自己都 `os.scandir` 不了（`PermissionError [WinError 5]`）；`mode=0o777/0o755` 正常（m46 报告 §1 实测）。
- pytest 的 `TempPathFactory.getbasetemp` 硬编码 `mkdir(mode=0o700)` → 裸跑全量 pytest 有 **24 个 tmp_path errors**（m46 首跑 475 passed, 1 skipped, 24 errors；不是用例失败）。
- 处置：`_analysis/sandbox_shim/sitecustomize.py` 把 `os.mkdir` 的显式 `mode` 强制按 `0o777` 创建（继承 ACL），`TEMP/TMP` 指向工作区内 `_analysis/refs/pytest_tmp_gate`。**不改任何项目源码/测试/镜像**；普通机器/fully-access 会话不需要它。
- 上一轮遗留：原垫片只在 `_analysis/refs/sandbox_site/sitecustomize.py`（refs 被 gitignore，不入库）→ 本次复制入库，并把用法写进入口/README。

## 2. 新增（入库）

| 文件 | 作用 |
|---|---|
| `_analysis/sandbox_shim/sitecustomize.py` | 入库垫片（m46 的 refs 版复制；注释说明成因/边界） |
| `_analysis/sandbox_gate.py` | 一条命令启动器：设 `PYTHONPATH=sandbox_shim`、`TEMP/TMP=_analysis/refs/pytest_tmp_gate`、`PYTHONUTF8`，原样调用 `_analysis/check_all.py` 并透传参数（含 `--fast`） |

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
Set-Location F:\gfx100s-emulator\pentax
& $PY -u _analysis\sandbox_gate.py            # 全量 510 门禁（不 --fast；~7 min）
& $PY -u _analysis\sandbox_gate.py --fast     # 四绿快检（pytest 全量 SKIP；~34 s）
```

> 若直接 `& $PY -u _analysis\sandbox_gate.py` 里子进程起来；实测命令中 `*>` 重定向日志到 `_analysis/m48_gate_full_*.txt` 即可留存。日志在 `_analysis/*.txt` 被 gitignore。

## 3. 实测结果（2026-12-17 02:49:58 → 03:01:40 本机）

### 3.1 全量 510（`check_all.py`，不 --fast；日志 `_analysis/m48_gate_full_0249.txt`）

```
  [OK  ] pytest 全量                       379.4s
         pytest 摘要：509 passed, 1 skipped, 1 warning in 378.69s (0:06:18)
  [OK  ] 严格基线 verify_all                  22.5s
  [OK  ] LV 回归 verify_lv                  15.8s
  [OK  ] 文档一致性 consistency_check           0.8s

四项检查：全部通过，总耗时 418.5 秒
```

- 510 collected（`pytest --collect-only`：510 tests collected in 0.19s，03:0x 复核）。
- 1 skipped = 既有按环境跳过那条；1 warning = `.pytest_cache` 继承 ACL 拒绝（历史遗留，无影响）。
- 起始 02:49:58（T0 02:49:57），日志 mtime 02:56:56；exit 0。

### 3.2 同 shim 环境其余复核（02:57–03:01）

| 项 | 结果 | 证据 |
|---|---|---|
| `verify_evening.py` | **9 段 16 项全 [OK]，0 FAIL，结论：全部通过**（03:01:40） | `_analysis/m48_verify_evening_0257.txt`（16× `[OK  ]`，9 个 `==` 段） |
| `m41_doc_audit.py` | 命中 162 / 已解释 162 / **未解释 0** | 03:0x |
| `run_ui.py --selfcheck` | 4 源全 OK，exit 0 | 03:0x |
| `run_demo.py --fast` | exit 0 | 03:0x |
| 镜像 | `sha256(p0_image.bin)=1B87BF35B290E4B4E8910BEB4055C34F97504B65E249AD65E5CCC0402BD14CFC`（16,838,656 B；未动） | `Get-FileHash` 03:0x |
| 冻结基线 | `verify_all` 绿（3,539,094 / 1,247 / 37 / 0 / `Root`） | gate 输出 |

## 4. 边界 / 重复

- 以上数字是 m46（510 collected）后的首次全量 510 门禁；m48/m49 改完源码后**需再跑一次全量**（图省时先 `--fast`，收尾重跑全量并更新入口/README 的测试数）。
- `sandbox_gate.py` 是环境适配器，不改变门禁内容（仍是 `check_all.py` 的四项）。
- 冒烟：`python _analysis/sandbox_gate.py --fast` 在 m48 后复测（见后续推进记录）。
