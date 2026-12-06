import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-自主推进记录-2026-12-05.md', '_analysis/_snip_m6de.md')
