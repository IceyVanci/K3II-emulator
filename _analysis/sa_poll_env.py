import sys
print("exe", sys.executable)
print("ver", sys.version)
try:
    import capstone
    print("capstone", capstone.__version__)
except Exception as e:
    print("capstone ERR", repr(e))
