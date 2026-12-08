import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-方向评估-v9.0-2026-12-06.md', '_analysis/_snip_v9b.md')
append_safely('docs/PENTAX-K3II-自主推进记录-2026-12-05.md', '_analysis/_snip_m8.md')
