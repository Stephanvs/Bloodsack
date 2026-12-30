#!/usr/bin/env python3
"""Usage: python3 tools/core/cycles.py PROGRAM [PROGRAM...] [--steps N] [--size N] [--runs N] [--max-cycles N]

Counts the processor cycles and the allocations of one step of the fixed crowd in examples/steady.
PROGRAM is what `blood build steady.main -o PROGRAM` writes. Several programs run in turn, so a busy
computer slows them alike. The cycles are those the program itself used, not the time that passed.

It also prints the most memory that the whole program held, which is more than the engine's share.

Each program runs for N steps and for 3 N steps. The difference leaves out the start of the program and
the crowd. Other work on the computer only ever adds cycles to a run, so the estimate is the least long run
less the least short run. A single difference can be far too small, when its short run was disturbed.
With --max-cycles it fails when the first program needs more cycles a step, or allocates.
"""
import argparse
import ctypes
import os
import re
import subprocess
import sys


class Memory(ctypes.Structure):
    """PROCESS_MEMORY_COUNTERS of Windows."""
    _fields_ = [("cb", ctypes.c_uint32), ("faults", ctypes.c_uint32)] + [
        (name, ctypes.c_size_t) for name in ("peak", "now", "a", "b", "c", "d", "e", "f")]


peaks = {}


def cycles(command):
    """The cycles a command used, and what it printed. Uses processor time off Windows."""
    child = subprocess.Popen([os.path.abspath(command[0])] + command[1:], stdout=subprocess.PIPE, text=True)
    out = child.communicate()[0]
    if child.returncode != 0:
        sys.exit(f"cycles: {command} failed with {child.returncode}")
    if sys.platform == "win32":
        used = ctypes.c_ulonglong()
        if not ctypes.windll.kernel32.QueryProcessCycleTime(ctypes.c_void_p(int(child._handle)), ctypes.byref(used)):
            sys.exit("cycles: Windows gave no cycle count")
        held = Memory(cb=ctypes.sizeof(Memory))
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(child._handle)), ctypes.byref(held), held.cb)
        peaks[command[0]] = max(peaks.get(command[0], 0), held.peak)
        return used.value, out
    import resource
    spent = resource.getrusage(resource.RUSAGE_CHILDREN)
    total = int((spent.ru_utime + spent.ru_stime) * 1e9)
    used = total - cycles.before
    cycles.before = total
    return used, out


cycles.before = 0


def main():
    ask = argparse.ArgumentParser(usage=__doc__)
    ask.add_argument("programs", nargs="+")
    ask.add_argument("--steps", type=int, default=200)
    ask.add_argument("--size", type=int, default=10000)
    ask.add_argument("--runs", type=int, default=7)
    ask.add_argument("--max-cycles", type=int, default=0)
    how = ask.parse_args()
    for p in how.programs:
        if not os.path.exists(p):
            sys.exit(f"cycles: there is no {p}. Build it with: blood build steady.main -o {p}")
    found = {p: [] for p in how.programs}
    said = {}
    for _ in range(how.runs):
        for p in how.programs:
            short, _out = cycles([p, str(how.steps), str(how.size)])
            long, out = cycles([p, str(3 * how.steps), str(how.size)])
            found[p].append((short, long))
            said[p] = out.strip()
    least = {}
    unit = "cycles" if sys.platform == "win32" else "ns of processor time"
    for p in how.programs:
        single = sorted((long - short) // (2 * how.steps) for short, long in found[p])
        least[p] = (min(long for _, long in found[p]) - min(short for short, _ in found[p])) // (2 * how.steps)
        print(f"{p}: {least[p]:,} {unit} a step of {how.size:,} entities, single pairs of runs from {single[0]:,} to {single[-1]:,}")
        print(f"  {said[p]}")
        if p in peaks:
            print(f"  at most {peaks[p] / 1048576:.1f} MiB in the whole program")
    first = how.programs[0]
    if how.max_cycles and least[first] > how.max_cycles:
        sys.exit(f"cycles: a step needs {least[first]:,} {unit}, and the limit is {how.max_cycles:,}")
    if how.max_cycles and int(re.search(r"allocations (\d+)", said[first]).group(1)) > 0:
        sys.exit(f"cycles: a step in a warm run allocates: {said[first]}")


main()
