"""Counts the CPU cycles of one step of the crowd, on Windows.

Usage: python examples/anim_check/cycles.py SPEED_EXE [OTHER_EXE] [--runs N]

SPEED_EXE is `blood build anim_check.cli.speed.main -o SPEED_EXE`. Cycles come from
QueryProcessCycleTime, which counts only while the process runs, so other programs disturb it far
less than they disturb a clock. A run without measured steps is subtracted. With two programs, the
runs take turns and the ratio of the medians is printed.
"""
import ctypes
import os
import statistics
import subprocess
import sys

# The crowd does the same work in every step, so a short run is enough.
STEPS = 120
WARM = 30
kernel = ctypes.WinDLL("kernel32", use_last_error=True)


def cycles(exe, steps):
    p = subprocess.Popen([os.path.abspath(exe), str(steps), str(WARM)], stdout=subprocess.PIPE, text=True)
    out = p.communicate()[0]
    if p.returncode != 0:
        sys.exit(f"{exe} ended with {p.returncode}")
    n = ctypes.c_ulonglong()
    if not kernel.QueryProcessCycleTime(ctypes.c_void_p(int(p._handle)), ctypes.byref(n)):
        sys.exit("QueryProcessCycleTime failed")
    return n.value, out


def main():
    args = sys.argv[1:]
    runs = 5
    if "--runs" in args:
        i = args.index("--runs")
        runs = int(args[i + 1])
        del args[i:i + 2]
    found = {exe: [] for exe in args}
    said = {}
    for _ in range(runs):
        for exe in args:
            empty, _ = cycles(exe, 0)
            full, said[exe] = cycles(exe, STEPS)
            found[exe].append((full - empty) / STEPS / 1e6)
    medians = []
    for exe in args:
        xs = sorted(found[exe])
        medians.append(statistics.median(xs))
        print(f"{exe}: million cycles a step, median {medians[-1]:.3f}, from {xs[0]:.3f} to {xs[-1]:.3f}, {runs} runs")
        print("  " + said[exe].strip().replace("\n", "\n  "))
    if len(medians) == 2:
        print(f"ratio = {medians[1] / medians[0]:.4f}")


main()
