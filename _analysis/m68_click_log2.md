# m68 补测日志（2026-12-18 03:54:49–03:55:26 本机）

> 覆盖缺口：4WL selection 1→0、Still p1→p2→p1、pb_detail_p2；另带完整 click 日志重放 M1 取消路径（03:55:18–03:55:24）。

```text
STATE   t=03:54:49 page=status mtime=03:54:40 sha=efca484d9370 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
PLAY    t=03:54:49 screen=(585,866) guard=OK | BEFORE page=status mtime=03:54:40 sha=efca484d9370 | AFTER page=pb_std mtime=03:54:49 sha=77141e4fd550 | fg_after=Tk
STATE   t=03:54:51 page=pb_std mtime=03:54:49 sha=77141e4fd550 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
KEY8F   t=03:54:51 screen=(838,803) guard=OK | BEFORE page=pb_std mtime=03:54:49 sha=77141e4fd550 | AFTER page=pb_select0 mtime=03:54:51 sha=9b62343de719 | fg_after=Tk
STATE   t=03:54:53 page=pb_select0 mtime=03:54:51 sha=9b62343de719 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WR     t=03:54:54 screen=(865,866) guard=OK | BEFORE page=pb_select0 mtime=03:54:51 sha=9b62343de719 | AFTER page=pb_select1 mtime=03:54:54 sha=2559d37115e3 | fg_after=Tk
STATE   t=03:54:56 page=pb_select1 mtime=03:54:54 sha=2559d37115e3 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WL     t=03:54:56 screen=(760,866) guard=OK | BEFORE page=pb_select1 mtime=03:54:54 sha=2559d37115e3 | AFTER page=pb_select0 mtime=03:54:56 sha=9b62343de719 | fg_after=Tk
STATE   t=03:54:58 page=pb_select0 mtime=03:54:56 sha=9b62343de719 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WR     t=03:54:58 screen=(865,866) guard=OK | BEFORE page=pb_select0 mtime=03:54:56 sha=9b62343de719 | AFTER page=pb_select1 mtime=03:54:58 sha=2559d37115e3 | fg_after=Tk
STATE   t=03:55:00 page=pb_select1 mtime=03:54:58 sha=2559d37115e3 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WOK    t=03:55:00 screen=(970,866) guard=OK | BEFORE page=pb_select1 mtime=03:54:58 sha=2559d37115e3 | AFTER page=pb_detail_p1 mtime=03:55:00 sha=c671b4042398 | fg_after=Tk
STATE   t=03:55:02 page=pb_detail_p1 mtime=03:55:00 sha=c671b4042398 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WR     t=03:55:02 screen=(954,866) guard=OK | BEFORE page=pb_detail_p1 mtime=03:55:00 sha=c671b4042398 | AFTER page=pb_detail_p2 mtime=03:55:02 sha=8aeb86f6971b | fg_after=Tk
STATE   t=03:55:04 page=pb_detail_p2 mtime=03:55:02 sha=8aeb86f6971b | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WL     t=03:55:05 screen=(849,866) guard=OK | BEFORE page=pb_detail_p2 mtime=03:55:02 sha=8aeb86f6971b | AFTER page=pb_detail_p1 mtime=03:55:05 sha=c671b4042398 | fg_after=Tk
STATE   t=03:55:06 page=pb_detail_p1 mtime=03:55:05 sha=c671b4042398 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
PLAY    t=03:55:07 screen=(744,866) guard=OK | BEFORE page=pb_detail_p1 mtime=03:55:05 sha=c671b4042398 | AFTER page=status mtime=03:55:07 sha=efca484d9370 | fg_after=Tk
STATE   t=03:55:09 page=status mtime=03:55:07 sha=efca484d9370 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
PLAY    t=03:55:09 screen=(523,866) guard=OK | BEFORE page=status mtime=03:55:07 sha=efca484d9370 | AFTER page=pb_std mtime=03:55:09 sha=77141e4fd550 | fg_after=Tk
STATE   t=03:55:11 page=pb_std mtime=03:55:09 sha=77141e4fd550 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
KEY8F   t=03:55:11 screen=(838,803) guard=OK | BEFORE page=pb_std mtime=03:55:09 sha=77141e4fd550 | AFTER page=pb_select0 mtime=03:55:11 sha=9b62343de719 | fg_after=Tk
STATE   t=03:55:13 page=pb_select0 mtime=03:55:11 sha=9b62343de719 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WR     t=03:55:13 screen=(865,866) guard=OK | BEFORE page=pb_select0 mtime=03:55:11 sha=9b62343de719 | AFTER page=pb_select1 mtime=03:55:13 sha=2559d37115e3 | fg_after=Tk
STATE   t=03:55:15 page=pb_select1 mtime=03:55:13 sha=2559d37115e3 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
4WOK    t=03:55:16 screen=(970,866) guard=OK | BEFORE page=pb_select1 mtime=03:55:13 sha=2559d37115e3 | AFTER page=pb_detail_p1 mtime=03:55:16 sha=c671b4042398 | fg_after=Tk
STATE   t=03:55:17 page=pb_detail_p1 mtime=03:55:16 sha=c671b4042398 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
KEY91   t=03:55:18 screen=(1164,803) guard=OK | BEFORE page=pb_detail_p1 mtime=03:55:16 sha=c671b4042398 | AFTER page=pb_detail_movie mtime=03:55:18 sha=9d1aaa014981 | fg_after=Tk
STATE   t=03:55:20 page=pb_detail_movie mtime=03:55:18 sha=9d1aaa014981 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
KEY8F   t=03:55:20 screen=(1028,803) guard=OK | BEFORE page=pb_detail_movie mtime=03:55:18 sha=9d1aaa014981 | AFTER page=pb_select1 mtime=03:55:20 sha=2559d37115e3 | fg_after=Tk
STATE   t=03:55:22 page=pb_select1 mtime=03:55:20 sha=2559d37115e3 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
KEY8F   t=03:55:22 screen=(865,803) guard=OK | BEFORE page=pb_select1 mtime=03:55:20 sha=2559d37115e3 | AFTER page=pb_detail_movie mtime=03:55:22 sha=9d1aaa014981 | fg_after=Tk
STATE   t=03:55:24 page=pb_detail_movie mtime=03:55:22 sha=9d1aaa014981 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
PLAY    t=03:55:24 screen=(818,866) guard=OK | BEFORE page=pb_detail_movie mtime=03:55:22 sha=9d1aaa014981 | AFTER page=status mtime=03:55:24 sha=efca484d9370 | fg_after=Tk
STATE   t=03:55:26 page=status mtime=03:55:24 sha=efca484d9370 | fg='PENTAX K-3 II 固件模拟器 · 虚拟界面'
```
