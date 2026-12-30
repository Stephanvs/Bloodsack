"""Counts the processor cycles of the mixer's fixed workload, on Windows.

usage: python examples/sound_check/cycles.py [--db DIR]. Run it from the workspace root.
Cycles vary less than time on a busy computer, because they do not run while another program does.
"""
import ctypes, os, pathlib, statistics, subprocess, sys
exe = pathlib.Path(".blood/speed.exe")
subprocess.run(["blood", "build", "sound_check.speed.main", "-o", str(exe), *sys.argv[1:]], check=True, stdout=subprocess.DEVNULL)
def cycles(name, calls):
    p = subprocess.Popen([str(exe.resolve()), name, str(calls)], stdout=subprocess.DEVNULL)
    p.wait()
    n = ctypes.c_ulonglong()
    ctypes.windll.kernel32.QueryProcessCycleTime(ctypes.c_void_p(int(p._handle)), ctypes.byref(n))
    return n.value
for name in ["speakers", "headphones", "song"]:
    # A run that mixes nothing has the same start, which is taken off.
    each = sorted((cycles(name, 1500) - cycles(name, 0)) / 1500 for _ in range(5))
    print("%s: %.0f thousand cycles for 10 ms of sound (median of 5, %.0f to %.0f)" % (name, statistics.median(each) / 1000, each[0] / 1000, each[-1] / 1000))
