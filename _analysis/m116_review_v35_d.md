# m116 · reviewer-v35-d 独立复核报告（Phase D）

- **复核者**：reviewer-v35-d（独立只读子代理）
- **复核对象**：`HEAD b11ca43`（`b11ca43c76044df36ec8a67ee300c40d897aa0fa`）相对父提交 `5ed8bf9`；工作目录 `F:\gfx100s-emulator\pentax`。
- **复核时状态**：复核开始至末段，已跟踪文件状态始终为 ` D c2probe_ok734gl1/frame.png`（未由本复核者改动）。复核末段另观察到未跟踪的 `debug.log`（根目录、4,014B、03:51:13 生成、内容为 Sogou 输入法日志；非本复核者创建、不在 HEAD，亦非本报告产物）；若正式 `release_check --strict` 时仍在，会同样使工作树变脏，交付前须清理并避免 IME 日志写入仓库根。
- **方法/边界**：`git show --stat`/`git diff`/`git ls-tree`/`git ls-files`/`git grep`、逐文件读取、独立运行 `tools/doc_guard.py`、`tools/collect_receipts.py`（真实 m113 final 日志、缺失日志、内存边界样例）、独立 AST 计数、实际 zip/manifest SHA-256 与字节比对、Markdown 链接解析。**未运行 pytest / 全量 CI / UI，未改代码、测试、既有文档或产物；只新增本报告。** 因此正式 clean-clone / `release_check --strict` 的最终实跑结果以主代理门禁为准，不在本报告冒充实测。

## 0. 结论摘要

**1 Blocker / 2 Major / 6 Minor / 2 Nit。** 工具主体可用、发布边界写得相当诚实，版本三处一致，CHANGELOG 覆盖完整；但**当前 HEAD 仍误入一个探针 PNG 且工作树有未提交删除**，且 **Phase D 收据在 m115/入口/验收中仍是待回填状态、README 已提前写“684 项全绿”**，`collect_receipts` 对真实 clone 日志的抽取能力被文档/测试高估。修完 Blocker 与 Major 后再作最终收口提交；最终提交哈希变化后须同步入口/清单/m115 收据。

## 1. Blocker（必须修）

### B1. HEAD 仍误入探针产物 `c2probe_ok734gl1/frame.png`，同时工作树脏（未提交删除）
- **位置/证据**：`git show --stat b11ca43` 列 `c2probe_ok734gl1/frame.png | Bin 0 -> 23209 bytes`；`git ls-tree -r --name-only HEAD` 含 `c2probe_ok734gl1/frame.png`；`git status --porcelain` = ` D c2probe_ok734gl1/frame.png`（即 HEAD 有、工作树已删、未提交）。该名字对应 `tests/test_ui_c2_responsive.py:37` 的 `tempfile.mkdtemp(prefix='c2probe_')` 探针前缀；仓库任何文档/索引均未把它列为交付物。
- **为何是 Blocker**：该提交声称已清理误入临时文件，但 HEAD 自身仍带临时二进制、且交付工作区不是干净树。对 b11ca43 做正式 clean checkout 会把这 23 KB 探针图带入包内；在当前工作区不加 `--allow-dirty` 跑 `release_check` 则 `git_clean` 必 fail（`tools/release_check.py:103-106`；末段并发的未跟踪 `debug.log` 也会造成同样的脏树阻断）。`tracked_artifacts_safe`（`tools/release_check.py:109`）只拒绝字体/zip/k3s/dmp/`p0_image.bin`，**不拒绝偶发 PNG**，所以正式严格检查也可能在“clean checkout b11ca43”上误放行。
- **建议修法**：从提交中移除 `c2probe_ok734gl1/frame.png`（amend 或新提交，并清空目录），确认 `git status --porcelain` 为空、`git show --stat` 无 `c2probe*`；把新 HEAD/跟踪数同步到最终收据；视需要把“未登记的根目录探针产物”加入 `tracked_artifacts_safe`/测试（至少禁 `c2probe_*`，或对根目录新增非常规目录做提示）。若坚持 HEAD 仍为 b11ca43，则无法同时得到干净工作树与无探针 HEAD，二者必须改其一。

## 2. Major（最终收口前必须处理）

### M1. Phase D 收据仍为“待填/回填/预计”，README 提前宣称 684 全绿；`doc_guard` 的 PASS 不覆盖这些
- **位置/证据**：
  - `_analysis/m115_phase_d_engineering.md:36-42`：`## 4. 收据（待填）`，6 行待填（提交、全量 gate、辅助/无字体、clean-clone、reviewer）。
  - `docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:132`：“在最终收尾提交中填入本节”；`docs/PENTAX-K3II-收口-v35.0-2026-12-20.md:150`：“最终门禁后回填”；`docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:84`：“提交后回填”；`docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md:37`：“Phase D 预计 +6 → collect 684（最终以入口 §9 为准）”；`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md:22`：“最终收据见入口 §9”。发布前清单第 63 行却已勾选“占位符守卫/本地 docs CI”。
  - `README.md:7` 标题仍为“最新（v35.0 Phase B / Menu P2）”，正文已写“测试 **684 项**全绿”。但 b11ca43 提交时 m115 §4、验收行 84 均说明 684 全量门禁尚未回填；提交说明也写“最终 gate/clean-clone/reviewer-v35-d 下续”。截至复核时仓库内只有 m113（678）的 final gate 日志，没有 684 的 final gate 收据。若主代理正在跑的门禁通过，这句届时可成立，但 b11ca43 自身没有对应收据支撑。
  - `tools/doc_guard.py:16-20` 只扫 README/CHANGELOG/VERSION + `docs/PENTAX-K3II-*v35.0-2026-12-20.md`，**不扫 m115**；实测 `active_files` 为 9 个，返回 `ok:true, hits:[]`，但把 m115 显式传入 `scan()` 得到 **6 个命中**（第 8 行字面占位符 + 第 38/39/41/42 行“待填（”）；其 `pending-receipt` 正则也不匹配“填入/回填”（不带“待”字）这类表述，故入口:132、验收:84 等均漏检。
- **为何是 Major**：这是最终交付证据完整性问题，不是工具小瑕疵。当前 HEAD 的“当前有效文档无待回填残留”只在排除 m115 与宽泛措辞后成立；若直接以 b11ca43 作最终交付，会留下 6 处待填和未兑现的“全绿”声明。
- **建议修法**：①最终 gate/辅助/无字体/clone/本复核结束后，回填 `m115 §4`、入口 §9、收口/验收/清单/索引，去掉“预计/最终以…为准/回填”口径，README 顶部改为 Phase D/RC 状态并仅在门禁通过后保留“684 全绿”；②让 doc_guard 覆盖 m115（先把 m115:8 的工具说明改写为不出现字面触发词，或给报告单独配置模式），或明确在工具/验收中声明 m115 由门禁收据人工审核、不属默认守卫；③补充“待填（/待填/回填/预计”等模式并加坏文件测试；④发布前清单“占位符”勾选应以覆盖 m115 后为准。

### M2. `collect_receipts` 对真实 m113 clone 日志抽取不完整，测试用“非真实形状”的合成日志掩盖；且可能把含失败的 pytest 摘要抽成干净数字
- **真实 gate 抽取（已核实正确）**：对 `_analysis/m113_gate_v35_c4_final.txt` 得到 `pytest={passed:678, skipped:0, warnings:1, seconds:361.92}`、`timings={verify_all:19.7, verify_lv:10.4, consistency:0.8, pytest_wall:362.6}`、`four_items_seconds=393.5`、`av_lines=149`、`wrapper exit=0/393.6s/2026-12-20 03:29:55`，与 m113 final 一致。
- **真实 clone 抽取（关键缺口）**：对 `_analysis/m113_clean_clone_v35_c4_final.txt` 仅得到 `HEAD 70db64a`、`collect={count:678, seconds:2.17}`、5 个步骤（collect 2.6/selfcheck 3.0/focused 18.2/fast_gate 30.8/demo_fast 10.8）、`four_items=30.7`、timings；**`pytest` 为缺失（None）**，实测 `focused` 只有 18.2s 步骤，没抽到 “186 passed”；`zip_bytes/tracked/initial` 也全为 None。原因是真实 clone 日志的 focused 输出只剩进度点，无 `186 passed in ...` 摘要，zip/tracked/initial 字段本就不在该日志。`m115:23` 只坦白了 zip/tracked，未说明 focused 通过数未抽到；而 `最终验收:80` 称“真实日志自动抽取数字与 m113/m111 一致”、入口/验收将其作为自动抽数能力展示，属于高估。
- **测试合成形状偏离真实日志**：`tests/test_d_engineering.py:49-59` 手工放入 `186 passed in 18.1s`、`zip_bytes`/`tracked`/`initial` 等真实 m113 clone 日志并不存在的行，`:69-70` 据此断言 `pytest.passed==186` 与 collect；这是“按解析器容易解析的形状造样本”，并未证明能从真实 clone 日志抽出收据全字段。
- **解析器健壮性**：`tools/collect_receipts.py:20-22` 用 `re.search(r'(\d+)\s+passed(?:...skipped)?(?:...warning[s]?)?\s+in ...')`：内存实测 `'1 failed, 677 passed, 0 skipped, 1 warning in 10.50s'` 被解析成 `passed=677` 且无任何 failed 字段；多处摘要时取**第一处**（`'100 passed...678 passed...'` 得 100）。作为“只读收据抽取/防手工填数”工具，不校验失败态会让坏门禁看起来接近通过；`tests:37-75` 无失败摘要、重复摘要、缺失默认日志、畸形 UTF-16 的测试。
- **缺失处理**：`tools/collect_receipts.py:51,68-75` 对缺失文件返回 `missing:true` 但进程 **rc=0**（实测缺失 gate/clone 的 `--json` 与 `--md` 均 rc0）；若 CI/收据脚本只检查退出码会静默放行。对报告型工具可以接受，但应显式 `--strict`/默认失败，或至少在文档标“缺失不非零”。UTF-16 BOM 探测对 `utf-16` 文件正确（合成测试已过）；无 BOM 的 UTF-16 会当 UTF-8 读失败，属可接受边界。默认路径指向 m113 final 日志（`collect_receipts.py:60-61`），对 Phase D m116 新日志须手工 `--gate/--clone`，文档目前给的也是 m113 命令（清单:56），不会自动抽新门禁。
- **建议修法**：①解析整条 pytest 摘要并捕获 failed/error，若存在失败/错误则标红/不生成“干净 passed”，多处摘要取最后并校验唯一；②修真实日志或抽取器：collect 段补全 focused/zip/tracked/initial 字段，或明确返回“不可用”并从保存的独立 summary 读取；③测试改为真实日志回归夹具（或至少一份脱敏真实形状的 clone 日志）+ 失败摘要/重复摘要/缺失文件/无 BOM 用例；④文档改为“gate 主要字段自动抽取；m113 clone 可抽 collect/步骤/四项，focused 186、zip、tracked 需其他收据”，删除“与 m113/m111 全量一致”的暗示，缺失文件返回非零或加 strict。

## 3. Minor

### m1. `release_check --allow-dirty` 的 warn 实际不可达；`--strict`/dirty 路径缺测试
- `tools/release_check.py:58-60` 的 `add()` 中 `status = 'pass' if ok else ('warn' if warn else 'fail')`，当 `ok=True, warn=True` 仍为 pass；`:105` 正是 `add('git_clean', True, ..., warn=bool(dirty))`。因此脏树 + `--allow-dirty` 显示 `git_clean: pass`、`warnings: []`（m115 preview JSON 即 `head=5ed8bf9, dirty_count=16, status=pass, warnings=[]`），不是意图中的 warn。建议先判 `warn` 或 `add(..., not dirty, ..., warn=a.allow_dirty)`，让脏树在 JSON 显式 warn；`--strict` 仍可按 `doc['ok']` 忽略 warning，但预览读者不会被 status=pass 误导。
- `:138` 的 `--strict` 仅在有 blocker 时退 1；不带 `--strict` 即使 `ok=false` 也 rc0，这是有意的预览语义，但 `tests/test_d_engineering.py:105-122` 只在 `--allow-dirty` 非 strict 下断言 JSON，未测试 `--strict` 遇到 fake zip/dirty 时 rc1，也未测试干净树 + `--allow-dirty` 是否仍 pass。`--allow-dirty` 语义应写为“忽略 git_clean blocker”，不能作为正式 RC 依据（m115:32 已如此声明）。
- clean-clone/导出目录无 `.git` 时 skip `git_clean`/`tracked_artifacts_safe`（`:95-101`）**合理**（无可比对的索引/工作树，避免把解包目录当脏仓）；但此时完全失去“跟踪物安全”检查，建议 clean-clone 侧另做独立文件清单/扩展名扫描或在收据中提示这两个检查为 skip，而非仅看 `ok:true`。

### m2. `release_check` 自称只读但会落 `.pytest_cache`；版本/文档数字检查偏窄
- `tools/release_check.py:37` 调 `pytest --collect-only -q -o addopts=`；`pytest.ini` 的 `addopts = -p no:cacheprovider -p no:faulthandler -q` 被整体清空，cacheprovider 反而启用，会在仓库根生成 `.pytest_cache`（`.gitignore:26` 忽略所以不脏树，但“只读”不严格）；并关闭了原有 faulthandler 设置。建议保留 `-p no:cacheprovider`（并显式处理 faulthandler），测试后断言无缓存写入。
- `check_doc_counts`（`:41-47`）只匹配入口“当前测试 **N 项**”与 README 第一个“**N 项**全绿”，不校验收口/验收/m115/清单/CHANGELOG 的计数与“684/678/181/670”等派生数字；`version` 检查把 `'35.0.0'` 写死在 `:69` 且输出 `'version': '35.0.0'`（`:130`），下个版本必须改代码而非自动读 VERSION。不阻断本次，但“文档数字对齐”的措辞应收窄或补全。

### m3. `ci_local.py` 的 `full` 并非完整门禁，且 fast/full 成功路径未入库、测试只真实跑 docs
- `tools/ci_local.py:19-35`：`full` = docs + `pytest_full` + `verify_all` + `verify_lv` + `selfcheck`；不包含 Phase B/C 需跑的无字体层、`verify_evening`、`run_demo.py --fast`、clean-clone/归档或 reviewer 复核。相比 `ci_local.py:7` 的“不替代正式 clean-clone reviewer 流程”说明，工具/文档没有同样显眼地列出前几项遗漏；“full PASS”容易被误读为发布门禁全绿。建议改名为 `gate`/`core-full` 或在 `--list`/文档明确列遗漏项，并把辅助/无字体/clean-clone 串成可审计的 release 流程。
- `tests/test_d_engineering.py:77-91` 只对 fast/full 做 dry-run 列表检查，真实执行仅 docs；没有覆盖 fast 真实通过、缺失 `p0_image` 退 3（`:58-59`）、任一步非零中断（`:77`）、超时 `rc=124`、`--out` 日志/`summary.json` 写入。主代理给出的 fast 21.91s（focused 19.35s）在仓库内没有对应 JSON/日志，m115 §2 只记了 docs 2.55s 与 preview，commit message 才提 fast PASS；建议把 fast 实跑输出保存并写入 m115 收据。
- `make_env`（`:37-45`）隔离 TEMP/PYTHONPATH 很好；但“无网络”未真正封锁（只是工具代码无网络调用 + 静态 AST 检查），测试仍可能通过子进程访问网络；这是声明边界问题而非当前已发现联网。

### m4. `doc_guard` 文档/实现小错：`--files` 实际不存在；模式较窄
- `m115:8` 与入口:126 声称“`--files` 可扫任意文件”，但 `tools/doc_guard.py:41` 只有位置参数 `files`，实测 `doc_guard.py --files README.md` → argparse `unrecognized arguments: --files`、rc2；测试用的是位置参数（`tests/test_d_engineering.py:30,34`）。应改文档为“位置参数可扫任意文件”，或加 `--files` 别名并测。
- `tools/doc_guard.py:12-13` 模式只匹配字面 `__PLACEHOLDER__/__PENDING__/{{...}}/待填（/待回填/待复核/待最终 gate/评审中`；不匹配普通 `待填`、`待填:`、`TBD/TODO/待补/未填`、跨行 `{{...}}`（逐行 scan，`{{` 与 `}}` 分行会漏）、编码损坏（`errors='replace'` 会吞掉非 UTF-8 文本）。作为轻量守卫可以接受，但不应被表述为通用占位检测；至少补 `待填(?!（)` 等常见变体和多行/多编码检查，或明确仅查本仓固定风格。

### m5. 文档索引中唯一坏链：历史索引 `PENTAX-K3II-文档索引-2026-12-17.md` 不存在
- `docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md:33` 链接 `[文档索引 2026-12-17](PENTAX-K3II-文档索引-2026-12-17.md)`；`docs/` 下实际只有 `PENTAX-K3II-文档索引-v35.0-2026-12-20.md`，目标不存在（对改动文档内全部 Markdown 相对链接检查，仅此一条断链）。建议删除该链接/改为说明“未归档”，或补上真实历史索引文件。

### m6. 便携 zip 校验/测试只覆盖“SHA 不一致”这一窄路径
- `tools/release_check.py:114-124` 只要求 zip 与同名 `.manifest.json` 存在，读 manifest 的 `verify_ok` 与 `zip.bytes/sha256`，重算 zip 的字节数与 SHA-256 对比；**不验证 zip 内容/manifest 的 schema/entry 列表，也不独立重算 `verify_ok`**。实际便携 zip 43,038,909B、SHA `e4f99069…f2885765` 与 manifest、清单:44 一致（已独立核对），所以当下产物没问题。
- `tests/test_d_engineering.py:116-122` 的伪造 zip 测试确实会让检查 fail——fake 内容 SHA 不等于 manifest 中 64 个 0，所以**不是空断言**，真走了哈希校验；但它没覆盖合法 zip/manifest 通过、缺 manifest、字节数不符、`verify_ok=false`、schema 错误等分支。若别人重算 fake 的 SHA 并写 `verify_ok:true`，检查会 pass，因此它只是“与旁车 manifest 一致”，不是签名/来源验证。建议把文档/清单措辞写成“对照本地 manifest 重算 SHA/字节”，补正常路径与缺件测试。

## 4. Nit

### n1. 文档小瑕疵
- `README.md:7` 顶部“最新”仍是“v35.0 Phase B / Menu P2”，同段已扩写 C1–C4 且未在标题体现 Phase D/35.0.0 RC；建议把顶部标成“v35.0 Phase D/未发布 RC”，把 Phase B 详述留在下方历史。
- `CHANGELOG.md:41` 末句“Blender/固件自然调度未解锁”：全仓改动文档中 “Blender” 仅此一处出现，与本项目无其他关联，疑为笔误/串场；建议删除或说明具体含义，否则读者会误以为存在 Blender 集成。
- `_analysis/m115_phase_d_engineering.md:22` 写 consistency 0.85s，保存的 `_analysis/m115_ci_docs_preview.json` 实为 0.84s（docs 总 2.55s、doc_guard 0.05、doc_audit 1.66）；计时轻微波动可接受，收据回填时建议取实测文件值或标“约”。

### n2. 最终收据里的 tracked 数字须按新 HEAD 重算
- `_analysis/m115_phase_d_engineering.md:24` 的 `tracked_artifacts_safe(4084 tracked)` 对应提交前 HEAD `5ed8bf9` 的预览（preview JSON 的 head 即 5ed8bf9）；`b11ca43` 实测 tracked = **4095**（移除误入 PNG 后应为 4094），clean-clone 的 initial 通常为 tracked+2 资产。最终回填不要直接复制 4084/4077 或旧 clone 数字。

## 5. 已核对通过 / 无问题项（正向证据）

1. **版本 35.0.0 三处一致**：`VERSION:1` = `35.0.0`；`k3ii/__init__.py:6` `__version__ = "35.0.0"`；`CHANGELOG.md:5` `## [35.0.0]`；`release_check` 预览与测试均要求三者一致。没有 `pyproject.toml/setup.py` 的第四处版本冲突；旧测试无 `0.0.1` 断言（git grep `__version__` 仅新测试引用）。
2. **CHANGELOG 覆盖与边界**：A/B/C1/C2/C3/C4/D 均有独立小节，覆盖 Phase B 648、C1 658、C2 673、C4 678、D 6 tests/684 口径，以及 C3 负结果、Phase A E1–E3 全负、C4 便携仅在已装 Python 的同一 Windows x64/96DPI 单屏验证、soak 30/90/300s 不外推小时级、unicorn wheel 无独立 license 文本、未发布/未签名/无 tag/无 remote/未上传；未发现把未测项写成通过，也未发现公开发布/远端 CI/法律审计的越界表述（除上文“684 全绿”与待回填时点问题）。清单 NO-GO 明确、未勾选项完整（用户授权、C3、干净 Windows/交互 bat、真实 DPI/多屏、许可证、可复现构建、remote/tag/签名流水线），并明确 `ci_local/release_check` 只是本地工具、reviewer 非外部法律/安全审计、AV149 未消除。
3. **未改旧基线/像素/固件**：`git diff --name-status 5ed8bf9 b11ca43` 仅含 `.gitignore`、README、CHANGELOG、VERSION、6 个 docs 文件、m115、`k3ii/__init__.py`、`tests/test_d_engineering.py`、4 个 tools、误入 PNG；无固件/镜像/检查点/像素基线/引擎/旧测试文件改动。`k3ii/__init__.py` 仅版本号一行变化。
4. **资产与便携产物实际核对**：`_analysis/p0_image.bin` 16,838,656B/SHA `1b87bf35…02bd14cfc`、`_checkpoints/boot.k3s` 859,973B/SHA `9bbf202b…d81b16add42` 与 release_check 期望及清单:31-32 一致；实际 `_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip` 为 43,038,909B、SHA-256 `e4f99069f672501b09c4a3873cef3094d1a4a396520fea067e964276f2885765`，与 manifest 的 `verify_ok=true`/`zip.bytes`/`zip.sha256` 及清单:44 一致。无 remote/tag：`git remote -v` 空、`git tag --list` 空；HEAD 非签名 commit。
5. **doc_guard 独立实跑**：只读运行 `tools/doc_guard.py --json` 扫描 9 文件、`hits=[]`、`ok=true`、rc0；README/CHANGELOG/checklist/index/entry/closure/acceptance/progress 无字面 `__PLACEHOLDER__/__PENDING__/{{待回填…` 残留（但存在 M1 所述“最终填入/回填/预计”语义残留与 m115 整份未纳入）。坏文件命中测试真实（__PLACEHOLDER__ 与待回填各命中）；`--json` schema 正确。
6. **测试计数与质量**：独立 AST 统计 `tests/test_*.py` 中 `def test_` 共 **670**，与 m115/入口/README/清单的计划口径一致；`test_d_engineering.py` 恰 6 个 test，覆盖 doc_guard 好/坏文件、collect 合成 gate/clone+UTF-16、ci_local 三层 dry-run+docs 实跑、版本/CHANGELOG 一致性、release_check schema/资产/计数/fake zip fail、工具静态离线；与 m115 §1/§2 的 6 tests 描述基本一致。测试在 clean-clone 无 `.git` 时靠 release_check 的 skip 分支可过，但 `test_release_check` 依赖真实 `_analysis/p0_image.bin`（缺失则 immutable_assets fail→ok=false）、依赖子进程/嵌套 pytest collect，不是纯 hermetic 单测；它固定用 `--allow-dirty`，因此从不覆盖干净 git 分支或 `--strict`。
7. **ci_local 结构**：docs 实跑由主代理/保存的 UTF-16 preview 证实 `ok=true,total_s=2.55`，步骤 doc_guard 0.05 / consistency 0.84 / doc_audit 1.66 全 rc0（m115 写 0.85 属四舍五入/另一轮）；fast 列表 24 文件（22 UI + C4 tooling 5 + session 17，AST 共 203 个 test defs，其中 UI 22 文件 181）；full 五步顺序正确、p0_image 缺失对 fast/full 退 3、单步超时 124 处理与遇错即停逻辑合理；`--dry-run/--list/--json/--out` 基本可用。未发现网络调用，但“无网络”并非隔离执行（见 m3）。
8. **未发布与复核边界**：m115/清单/索引/CHANGELOG 均反复声明未发布、未上传、未签名、无 tag/无 remote；最终验收对 Phase D 门禁行明确写“最终门禁结果见入口 §9 收尾（提交后回填）”，没有把尚未跑的最终门禁冒充已通过；m115 §3 对 `release_check` 非法律/安全审计、clean-clone 非 git skip、`--allow-dirty` 仅开发/测试用途等限制说明诚实。

## 6. 给主代理的收尾顺序建议

1. 先清 B1：`git rm`/amend 移除 `c2probe_ok734gl1/frame.png`（并确认无其他根目录探针目录），记录新 HEAD；随后再跑正式全量 gate/clean-clone（否则 tracked/zip/收据都得重来）。
2. 跑完门禁后按实际输出回填 m115 §4、入口 §9、收口、验收、清单、索引与 README 顶部；把 README“684 全绿”绑定到真实 final gate 收据，去掉“预计/最终以…为准”。
3. 处理 M2/m1–m6：至少修真实日志抽取/失败摘要/文档边界、`--allow-dirty` warn 或严格测试、`--files` 文档错误、坏历史链接；再生成最终 reviewer addendum（本报告不替代最终收据）。

*本报告由 reviewer-v35-d 只读复核生成；未运行 pytest/全量 CI，未修改代码/测试/既有文档/产物。*
---

## Addendum（2026-12-20 复核修订提交 `af3240e`）

- **复核对象**：`HEAD af3240e`（相对父 `5ed8bf9`；对比前版 `b11ca43`）。只读检查 `git show/diff/ls-tree/status`、新工具/测试全文与差分、独立运行 `doc_guard`/`collect_receipts`、内存边界样例、链接/AST/实际 zip-manifest 核对。**未运行 pytest/全量 gate/clean-clone/UI**，正式全量重跑结果以主代理为准。
- **复核时状态**：复核开始 `git status --porcelain` 为空；HEAD 树内无 `c2probe|pytest-of|pytest-cache-files|debug.log`；根目录无 `c2probe*`/`debug.log`（仅剩被 ignore 的 `pytest-cache-files-kfjtjjyy`、`pytest-cache-files-twnn_17f` 空/缓存目录，不进 HEAD/status）。追加本 addendum 后报告文件变为已修改未提交，需纳入收尾提交；除此未改任何文件。

### 结论

**0 Blocker；1 Major 尚未闭环（M1）；M2 代码/测试已闭环、余 1 项文档 Minor；B1 已闭环。** 其余为 Minor/Nit，不阻断。`af3240e` 比 `b11ca43` 明显收敛，但**不能把 af3240e 当作“最终收据已填完”的最终交付提交**：m115 仍有 5 个 `FINAL_*` 占位标记和 1 处“最终门禁后填入”，而 doc_guard 对它们仍返回全绿。

### 原 findings 逐项闭环判断

#### B1 — **已闭环**
- `git diff --stat b11ca43 HEAD` 显示 `c2probe_ok734gl1/frame.png | Bin 23209 -> 0 bytes`；`git ls-tree -r --name-only HEAD` 无 `c2probe`/`pytest-of`/`pytest-cache-files`/`debug.log`；`git status --porcelain` 复核时为空；根目录 `c2probe*`/`debug.log` 已不在磁盘。
- `.gitignore` 末尾新增 `c2probe_*/`、`debug.log`（连同已有 `pytest-of-*/`、`pytest-cache-files-*/`）；HEAD tracked 总数 **4095**（原 4095 − PNG + 本报告，最终数字以收尾提交为准）。
- 备注：磁盘残留两个 ignored `pytest-cache-files-*` 目录（很可能测试再次生成），不影响 git 干净/树内容；打包若只走 git 跟踪物则无影响。

#### M1 — **未完全闭环（仍为 Major，待收尾 docs 提交）**
- **已改善**：m115 §4 已补初轮 `b11ca43` 的 **684 passed / 0 skipped / 1 warning / 370.21s**（独立解析 `_analysis/m116_gate_v35_d_final.txt`：`failed=0, errors=0, AV149, 四项401.6s, wrapper exit0/401.7s @03:52:44`，与 m115:45 一致）；README:7 的“684 项全绿”现在有该初轮 gate 收据支撑（但仍需 af3240e 最终 gate 替换/补证）。清单:37 已改 collect 684/源 def 670，去掉“预计”；索引:33 已改指向实际存在的 `PENTAX-K3II-审计文档-2026-12-17.md`，改动文档全部 Markdown 相对链接已独立复查 **0 坏链**；入口:126/m115:8 已改“显式位置参数”，`doc_guard.py --files` 误写修复。
- **仍未闭环（Major）**：`_analysis/m115_phase_d_engineering.md:46-50` 仍写 `FINAL_HEAD`、`FINAL_GATE`、`FINAL_AUX`、`FINAL_CLONE`、`FINAL_ADDENDUM`，`:26` 仍写“正式 final gate/辅助/无字体/clean-clone/reviewer-v35-d 收据见 §4（最终门禁后填入）”；入口:132/收口:150/验收:84 仍写“最终收尾提交中补录/最终门禁后补录/提交后补录”。这作为“收尾待办”可如实接受，但**当前 af3240e 本身不是完成态**。
- **守卫漏检（同属 M1，需修）**：独立运行 `tools/doc_guard.py --json` 得 `rc=0, scanned=11, hits=0`；m114/m115 已纳入默认扫描，但内存实测 `FINAL_HEAD`、`FINAL_GATE`、`最终门禁后填入` 均 **0 命中**（当前 `PATTERNS` 仅匹配 `填入本节`、有限“回填”语境和旧字面词）。因此 doc_guard 的 “11 文件 0 命中”不能证明 m115 无占位。另 `tools/doc_guard.py:5-6` docstring 仍称“历史报告与 _analysis/refs 不在默认范围”，与新增 `REPORT_FILES`（m114/m115）不符。
- **修法**：收尾提交把 m115:26、:46-50 全部替换为实际 HEAD/gate/aux/clone/addendum 收据，并同步入口/收口/验收/清单/索引/README 顶部与进度；`doc_guard` 增加 `FINAL_[A-Z][A-Z0-9_]*`（或明确的尖括号/全大写占位标记）与“最终门禁后填入/待补录”等模式，并为这些模式加坏文件测试；更新 docstring。注意不要把完成态写成“收据已回填”（当前宽泛 `回填` 正则会把“已回填”误报为待回填）。

#### M2 — **代码/测试闭环；余 1 项文档 Minor**
- **已修复并独立验证**：真实 m113 gate 仍抽出 `{passed:678, failed:0, errors:0, skipped:0, warnings:1, seconds:361.92}`、`collect=None`、四项 393.5、AV149；真实 m113 clone 仍抽出 HEAD `70db64a`、collect 678/2.17、5 步（focused 18.2 等），且 **不再有 `pytest` 键/不伪造 186**。内存实测 `'1 failed, 677 passed, 0 skipped, 1 warning in 10.50s'` → `{passed:677, failed:1, errors:0,...}`；`'2 errors, 680 passed, 1 skipped, 2 warnings in 22.25s'` → 保留 errors=2；双摘要取最后（100→678）；缺失 gate/clone 实测退出 **rc=2**（原为 0）。测试已改为真实 clone 的双 `-q` 进度点形状，新增 failed/errors/多摘要/缺失断言。
- **余文档 Minor**：`docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:80` 仍写“真实日志自动抽取数字与 m113/m111 一致”；实际 m113 clone 仍无法抽到 focused 186/zip/tracked/initial（m115:23 已说明 zip/tracked None，未提 186；没有 m111 抽取收据）。建议改为“gate 核心字段与 m113 一致；clone 抽 collect/步骤/四项，focused 计数等需另据正文/完整日志”。
- **余 Nit**：正则仅支持 failed/error/errors/deselected 作为 `passed` 的**前缀**；内存实测 `'677 passed, 1 error in 10.50s'` 与 `'1 error in 0.05s'` 返回 `None`（安全：不冒充干净通过，但会漏抽），测试未覆盖 errors 后置/纯 error；可补断言或扩展后缀解析。

### 其余 Minor/Nit 复核
- **allow-dirty（原 m1）已改善**：`tools/release_check.py:105-106` 改为 `add('git_clean', not dirty, ..., warn=(dirty and allow_dirty))`；按 `add` 规则脏树+allow-dirty → `status=warn` 且进入 `warnings`，不再误标 pass；`collect_count` 已加 `-p no:cacheprovider`（`:37`）。仍缺 `--strict` 脏树/fake zip 退 1 的测试，`--allow-dirty` 仅预览的边界仍应保持显式。
- **zip（原 m6）已改善**：`tools/release_check.py:121-125` 增加 `zf.namelist()`/`testzip()`、`z.files == len(names)`、`len(names)>0`；实际便携 zip 独立核对 entries=1882、testzip=None，manifest `zip.files=1882`（int）匹配，真实产物可通过；新测试 fake2 改对 sha/bytes 但 files=999，确由 entries 不一致 fail。仍只校验“与旁车 manifest 的字节/SHA/条目数/可读性一致”并信任 `verify_ok`，非签名/来源验证——m115 已按本地 manifest 校验表述，可保留为边界。
- **ci_local full（原 m3）部分改善，余 Minor**：`tools/ci_local.py:29-36` 已在 full 末尾加 `verify_evening`、`demo_fast`（测试:101 断言，静态合理）；但 `docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:128` 与 `_analysis/m115_phase_d_engineering.md:10` 的 full 定义仍只列 `docs+全量 pytest+verify_all+verify_lv+selfcheck`，漏写新增两步；仍无 fast/full 真实运行/缺失资产/超时/非零中断测试。请收尾时同步文档并把 full 实跑收据入库。
- **README 顶部（原 Nit）仍在**：`README.md:7` 仍标“最新（v35.0 Phase B / Menu P2）”，未反映 Phase D/35.0.0；`CHANGELOG.md:41` 仍含无解释的“Blender”；m115:22 仍写 consistency 0.85s（实测预览 0.84s）。均不阻断。
- **新 Minor（证据保全，建议立即处理）**：m115:45 把初轮 `b11ca43` gate（03:52:44，684/370.21s）记在 `_analysis/m116_gate_v35_d_final.txt`，而 m115:47 又写最终 gate 见该文件“之后最终日志”。当前该路径只有初轮日志；若重跑沿用同名文件会**覆盖初轮证据**。建议初轮另存 `_analysis/m116_gate_v35_d_initial_b11ca43.txt` 并把 m115:45/README 的初轮引用改过去；最终版用不同文件名（或在 m115 明示覆盖关系并保留初轮副本），重跑后再回填。
- **最终收据数字提醒**：m115:24 的 tracked 4084 属于提交前 preview `head=5ed8bf9`；af3240e HEAD 实测 tracked **4095**，最终收尾提交/clean-clone 请按实际新 HEAD 重算，不要沿用 4084/4077。commit message 仍写“doc_guard 9文件0命中”，与修订后默认 11 文件不一致（amend 时一并更新即可）。

### 最终判定

- **B1：closed（确认）**。
- **M2：closed（代码与测试）；文档残留 Minor 见上**。
- **M1：partial / 仍开放（Major）**——初轮收据、README 684 依据与 doc_guard 覆盖已补，但 af3240e 内仍存在 `FINAL_*` 占位和待填入语境且守卫漏检；必须在收尾 docs 提交彻底回填并让守卫能识别，才能宣布闭环。
- **0 Blocker；当前剩 1 Major（M1 收尾占位/守卫漏检）**；无新增 Blocker/Major 级代码回归。

*Addendum 由 reviewer-v35-d 只读复核；未运行 pytest/gate/clone/UI。*
---

## Addendum-2（2026-12-20 复核 `1a2db2d`）

- **复核对象**：`HEAD 1a2db2d` 相对 `af3240e`（未 amend，保留 af3240e 历史）。复核开始 `git status --porcelain` 为空；HEAD 树及根目录无 `c2probe/pytest-of/debug.log`；tracked = **4095**。仅做只读检查：`git diff/show/status/ls-tree`、读取 m115/工具/测试/文档、独立运行 `doc_guard`、独立解析初轮/af3240e 两份 gate 日志、内存模式探针、链接与 AST 计数。**未运行 pytest/全量 gate/clean-clone/UI**。追加本 Addendum-2 后仅报告文件为已修改未提交状态，必须纳入收尾提交。

### 结论（第二次）

**0 Blocker；0 剩余 Major。M1 主体已闭环；仅余 1 项文档/守卫小项（Minor，非阻断最终收尾），另有若干既有 Nit。** `1a2db2d` 的代码、测试与文档方向符合上轮要求，可以作为最终收尾前的候选提交；最终收尾提交须补入最终 gate/aux/clone/addendum 收据、清掉仍存的“最终门禁后填入/补录”待办措辞，并把本 Addendum-2 入库。

### M1 — **主体闭环（确认）**；余 1 项 Minor 盲点非阻断
- **已闭环证据**：
  - `_analysis/m115_phase_d_engineering.md:36-45` 已无 `FINAL_HEAD/FINAL_GATE/FINAL_AUX/FINAL_CLONE/FINAL_ADDENDUM` 占位；§4 实填初轮与 af3240e 两次 gate 收据及实测工具数字。独立运行 `collect_receipts`：`m116_gate_v35_d_initial_b11ca43.txt` → 684 passed / 0 skipped / 1 warning / 370.21s、四项 401.6、AV149、exit0 @03:52:44；`m116_gate_v35_d_af3240e.txt` → 684 passed / 0 skipped / 1 warning / 371.15s、四项 402.5、AV149、exit0 @04:02:56；与 m115:38/41 完全一致。初轮日志已另存，af3240e 日志独立保存（SHA-256 前 12 位分别 `b1729690c4e3`、`7bc025787d8a`），互不覆盖。
  - `doc_guard.py` 已加 `FINAL_[A-Z][A-Z0-9_]*` 占位模式、`待补录`、`填入(?:本节|本|到|收据|结果)` 与回填语境；坏文件测试断言 `FINAL_HEAD`/`填入本节`/`待回填` 命中，并断言默认扫描包含 `m115_phase_d_engineering.md`、`m114_phase_a_results.md`；docstring 已改为默认含 m114/m115。独立运行 `doc_guard --json`：`rc=0, scanned=11, hits=0`；内存探针 `FINAL_HEAD`/`FINAL_GATE`/`待补录` 均命中。
  - README 顶部标题已改“v35.0.0…全阶段/未发布”，684 有 af3240e gate 收据支撑；`CHANGELOG:41` 已去 Blender；入口:128 与 m115:10 的 full 已补 `verify_evening`/`demo_fast`；最终验收:80 已收窄为“真实 clone 双-q 无摘要不伪造 pytest，仅抽 HEAD/collect/5 步耗时”，与实测一致；清单/索引/进度已同步。独立链接检查（README/CHANGELOG/6 份 v35 文档）**0 坏链**；AST 计数仍为源 `def test_`=670、D tests=6。
- **余 Minor（唯一未完全干净的 M1 尾项；不阻断最终收尾，但收尾时须处理）**：当前有效文档仍有“最终收据待补录”的语句，且 **doc_guard 未覆盖这些措辞**：`_analysis/m115_phase_d_engineering.md:26`（“正式 final gate/辅助/无字体/clean-clone/reviewer-v35-d 收据见 §4（最终门禁后填入）”；`m115:43` 也写“最终 addendum 记录在收尾提交与入口 §9”）、`docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:132`（“最终收尾提交中补录本节”）、`docs/PENTAX-K3II-收口-v35.0-2026-12-20.md:150`（“最终门禁后补录”）、`docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:84`（“提交后补录”）。内存实测 `doc_guard` 对 `最终门禁后填入` 仍 **0 命中**（仅 `填入本节` 被覆盖），`补录` 仅匹配带“待”字的 `待补录`；因此 **11 文件 0 命中目前不能证明收尾待办已清**。此外 `收据已回填` 这类完成态会被宽泛回填正则误报（当前文档未出现）。
- **建议（收尾提交）**：最终 gate/aux/clone/addendum 实填后，同时把 m115:26/43、入口:132、收口:150、验收:84 改成实收据叙述（删除“最终门禁后填入/补录/记录在收尾提交”类未来时）；doc_guard 增补 `最终门禁后填入|补录(?:本节|收据|结果)?` 的未完成语境（避免误伤“已补录/已回填”，可用否定前后瞻或显式“待补录/须补录/后补录”），并加坏文件测试与一条完成态不误报测试。收尾后独立复查 `FINAL_`/`填入`/`补录` 应只剩完成态说明。**这项是 Minor：只要收尾提交按上述落实，不阻断最终收尾；若收尾时遗漏这些措辞，当前守卫会给出假全绿。**

### M2 — **closed（含文档）**
- `docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:80` 已按真实抽取能力收窄；与 `m115:23/44`、工具实际行为一致；m113 gate 678/0/1/361.92 与 clone（无 `pytest` 键、不伪造 186；collect 678/2.17、5 步）经再跑仍一致。上轮余文档 Minor 已闭环；仅保留既有 Nit：failed/error/errors 只支持作为 `passed` 前缀（如 `677 passed, 1 error in ...` 返回 None，属安全漏抽）、测试覆盖 errors 前缀已够当前需求，不阻断。

### B1 与其余项复核
- **B1**：仍闭环。`git status` 为空（追加本 addendum 前），HEAD 树无 stray，根目录无 `c2probe*`/`debug.log`；`.gitignore` 的 `c2probe_*/`/`debug.log` 保留；tracked 4095（含 m116 报告）。
- **旧 Minor/Nit 状态**：release_check allow-dirty warn、collect 无 cache、zip entries/testzip、索引链接、清单数字、ci full 说明、README 标题、Blender 均已在代码/文档中确认改善或修复。余 Nit：m115:24 仍保留早期“warnings=[] / 9→11”预览叙述，但已明确标“提交前预览”，与 :44 当前 `warnings=['git_clean']` 实测并列，不构成矛盾；m115:22 consistency 仍写 0.85s（保存的 docs 预览为 0.84s，计时波动）；CHANGELOG:40 仍写“计划 collect 684”，可顺手改为已完成口径。均不阻断。
- **证据文件名提醒**：当前 `_analysis/m116_gate_v35_d_final.txt` 的 SHA 前 12 位与 `m116_gate_v35_d_af3240e.txt` 相同（`7bc025787d8a`，04:02:56 的 af3240e 日志副本）；最终 1a2db2d 重跑完成后，请确保 `m116_gate_v35_d_final.txt` 被新日志替换或在收据中写清新的最终日志路径，同时保留 initial 与 af3240e 两份历史日志。**收尾新增/提交 Addendum-2 及其他文件后 tracked 数会变，最终收据请以 `git ls-tree -r HEAD`/clean-clone 实测为准，不要照抄 4095 或旧 4084/4077。**

### 最终判定（Addendum-2）
- **B1：closed。**
- **M1：closed（主体与 FINAL_* 占位/守卫/测试）；仅余 1 项非阻断 Minor：待收尾实填后的“填入/补录”语义仍未被守卫覆盖，须在收尾提交清理并补模式。**
- **M2：closed（代码、测试、文档口径）。**
- **当前 0 Blocker / 0 剩余 Major；余 Minor/Nit 均为文档/守卫尾项，不阻断最终收尾（前提：收尾提交完成最终收据回填、清掉上述待办措辞、纳入本 Addendum-2 并复跑最终门禁/clean-clone）。**

*Addendum-2 由 reviewer-v35-d 只读复核；未运行 pytest/gate/clone/UI，未改代码/测试/既有文档/产物，仅追加本报告。*


