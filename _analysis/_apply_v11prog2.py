import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md', '_analysis/_snip_v11prog2.md')
