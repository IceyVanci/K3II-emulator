import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import tkinter as tk
root = tk.Tk()
root.withdraw()
print('Tk 可用：', root.tk.call('info', 'patchlevel'))
img = tk.PhotoImage(width=8, height=8)
print('PhotoImage 可用，尺寸', img.width(), img.height())
root.destroy()
print('OK')
