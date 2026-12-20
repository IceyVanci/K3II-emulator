

"""运行轮廓（_analysis/profiles.py）的自检。

为什么放在 tests 里而不是只靠脚本：
    profiles.py 是「实验条件」的唯一事实来源，一旦它悄悄漂了，所有标注轮廓的结论都会失真。
    这里用一条断言把 P-cold 钉在冻结基线上，任何人改坏 profiles.py 都会立刻红。

注意：这和 tests/test_profiles.py（设备 profile，另一套概念）不是一回事。
"""

import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROFILES_PY = ROOT / "_analysis" / "profiles.py"


def _load_profiles():
    if not PROFILES_PY.exists():
        pytest.skip("缺少 _analysis/profiles.py")
    spec = importlib.util.spec_from_file_location("k3ii_run_profiles", PROFILES_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_unknown_run_profile_fails_loudly():
    """写错轮廓名必须立刻报错，不能静默退回默认值。"""
    p = _load_profiles()
    with pytest.raises(KeyError):
        p.build("no-such-profile")


def test_p_cold_reproduces_the_frozen_baseline():
    """P-cold 必须逐项等于严格基线五项 —— 这是「口径没漂」的机器判据。"""
    p = _load_profiles()
    r = p.run("P-cold")
    assert r["stop_reason"] == "idle-wfi"
    assert r["instructions"] == 3_539_094, r["instructions"]
    assert r["ticks"] == 0
    assert r["console_chars"] == 6
    assert r["console"] == "Root\r\n"
    assert r["device_writes"] == 1_247, r["device_writes"]
    assert r["tcb_states"] == {0: 7, 2: 2, 8: 87}, r["tcb_states"]
