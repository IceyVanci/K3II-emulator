
### 新增 2 条「运行轮廓自检」（tests/test_run_profiles.py）

`profiles.py` 是「实验条件」的唯一事实来源。一旦它悄悄漂了，所有标注轮廓的结论都会失真。
所以把它也纳入 pytest：

| 测试 | 钉住的东西 |
|---|---|
| `test_p_cold_reproduces_the_frozen_baseline` | `P-cold` 必须逐项等于严格基线五项（3,539,094 / idle-wfi / 6 字符 / 1,247 / TCB 分布） |
| `test_unknown_run_profile_fails_loudly` | 写错轮廓名必须抛 `KeyError`，不许静默退回默认值 |

注意与既有的 `tests/test_profiles.py` 区分：那个测的是**设备 profile**（shadow 设备的多套互斥假设），
和这里的**运行轮廓**是两套概念。命名上确实容易混，已在两个文件里各写一句说明。

测试总数 153 → **155**。
