#!/usr/bin/env python3
"""Usage: python examples/phys2_check/cycles.py PROGRAM [PROGRAM...] [--load NAME] [--runs N] [--max-cycles N]

Use --long for longer steady intervals and --samples to retain every reading.

Counts the processor cycles of one step of the fixed workloads of `phys2_check`. PROGRAM is what
`blood build phys2_check.main -o PROGRAM` writes. Several programs run in turn, so a busy
computer slows them alike.

A workload runs for A and for B steps, and the difference is the cost of the steps between them. The
cycles are those the program itself used, not the time that passed. The least of the runs is the best
estimate, because other work only adds cycles. With several programs, the last number is the median of
how much each needed of what the first one needed in the same round. It fails when repeated runs end in different bits. With --max-cycles it also refuses a warm
step that allocates.
"""
import argparse, ctypes, os, re, subprocess, sys

# From step, to step, bodies.
LOADS = {"pile": (200, 300, 6000), "boxes": (40, 140, 10000), "stacks": (40, 140, 10000), "roam": (20, 120, 10000), "asleep": (2000, 42000, 1000), "tiles200": (50, 250, 200), "tiles1000": (50, 250, 1000), "tiles4000": (50, 250, 4000)}


def run(command):
    child = subprocess.Popen([os.path.abspath(command[0])] + command[1:], stdout=subprocess.PIPE, text=True)
    if run.one_core:
        if sys.platform == "win32":
            mask, system = ctypes.c_size_t(), ctypes.c_size_t()
            handle = ctypes.c_void_p(int(child._handle))
            if not ctypes.windll.kernel32.GetProcessAffinityMask(handle, ctypes.byref(mask), ctypes.byref(system)):
                sys.exit("cycles: Windows gave no affinity mask")
            if not ctypes.windll.kernel32.SetProcessAffinityMask(handle, ctypes.c_size_t(mask.value & -mask.value)):
                sys.exit("cycles: Windows refused one core")
        else:
            os.sched_setaffinity(child.pid, {min(os.sched_getaffinity(child.pid))})
    out = child.communicate()[0]
    if child.returncode != 0:
        sys.exit(f"cycles: {command} failed with {child.returncode}")
    if sys.platform == "win32":
        used = ctypes.c_ulonglong()
        if not ctypes.windll.kernel32.QueryProcessCycleTime(ctypes.c_void_p(int(child._handle)), ctypes.byref(used)):
            sys.exit("cycles: Windows gave no cycle count")
        return used.value, out.strip()
    import resource
    spent = resource.getrusage(resource.RUSAGE_CHILDREN)
    total = int((spent.ru_utime + spent.ru_stime) * 1e9)
    used, run.before = total - run.before, total
    return used, out.strip()


run.before = 0
run.one_core = False


def main():
    ask = argparse.ArgumentParser(usage=__doc__)
    ask.add_argument("programs", nargs="+")
    ask.add_argument("--load", default="pile,boxes,stacks,roam,asleep")
    ask.add_argument("--runs", type=int, default=5)
    ask.add_argument("--max-cycles", type=int, default=0)
    ask.add_argument("--long", action="store_true", help="longer boxes and asleep intervals, to reduce startup noise")
    ask.add_argument("--samples", action="store_true", help="print every paired cycle sample")
    ask.add_argument("--one-core", action="store_true", help="pin each child to its first allowed logical processor")
    how = ask.parse_args()
    run.one_core = how.one_core
    if how.long:
        LOADS.update({"boxes": (200, 800, 10000), "asleep": (2000, 4200000, 1000)})
    for name in how.load.split(","):
        a, b, bodies = LOADS[name]
        found, said = {p: [] for p in how.programs}, {p: set() for p in how.programs}
        for _ in range(how.runs):
            for p in how.programs:
                short, _out = run([p, "load", name, str(a)])
                long, out = run([p, "load", name, str(b)])
                found[p].append((long - short) // (b - a))
                if how.samples:
                    print(f"sample {name} {os.path.basename(p)} round {_} cycles {found[p][-1]}", flush=True)
                said[p].add(out)
        for p in how.programs:
            runs = sorted(found[p])
            # Both ran in the same round, under the same load, so the ratio is steadier than the counts.
            ratio = sorted(x / y for x, y in zip(found[p], found[how.programs[0]]))[len(runs) // 2]
            print(f"{name:7} {os.path.basename(p):14} least {runs[0]:>12,} median {runs[len(runs) // 2]:>12,} most {runs[-1]:>12,} cycles a step, {runs[0] // bodies:,} a body, {ratio:.3f} of the first")
            print("        " + " | ".join(sorted(said[p])))
            if len(said[p]) > 1:
                sys.exit("cycles: the same workload ended in different bits")
            count = re.search(r"allocations (\d+)", next(iter(said[p])))
            if how.max_cycles and count and int(count.group(1)) > 0:
                sys.exit("cycles: a warm step allocates")
            if how.max_cycles and runs[0] > how.max_cycles:
                sys.exit(f"cycles: a step needs {runs[0]:,} cycles, and the limit is {how.max_cycles:,}")


main()
