import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
print('hello')
print('capstone?', end=' ')
import capstone
print('ok', capstone.__version__ if hasattr(capstone,'__version__') else '?')
