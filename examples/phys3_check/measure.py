"""Times phys3 with the clock and with CPU cycles. Windows only, because it asks Windows for the cycles.

    python examples/phys3_check/measure.py [WORKLOAD ...] [--threads] [--runs N] [--exe FILE]

Run it from the root of the repository. It builds phys3_check.speed.main, runs every workload N times (3 when not given), and prints the median
run. The cycles of a step are those of a run with all steps, less those of a run that only builds and
warms the scene, divided by the steps. The second line of a
workload holds the mean milliseconds of each stage of a step. Cycles hardly grow when
other programs take the processor. With --threads they are the cycles of all threads together.
"""
import ctypes, os, statistics, subprocess, sys

QUERY = ctypes.windll.kernel32.QueryProcessCycleTime
QUERY.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulonglong)]

PARTS = ["pairs", "collide", "prepare", "solve", "move", "rest"]


def run(exe, *args):
    child = subprocess.Popen([exe, *args], stdout=subprocess.PIPE, text=True)
    text = child.communicate()[0]
    cycles = ctypes.c_ulonglong()
    if not QUERY(int(child._handle), ctypes.byref(cycles)):
        sys.exit("Windows did not say how many cycles the program took.")
    if child.returncode != 0:
        sys.exit(f"{exe} {' '.join(args)} stopped with exit code {child.returncode}.")
    return text.split(), cycles.value


def main():
    args, runs, exe, names, more = sys.argv[1:], 3, None, [], ["one"]
    while args:
        a = args.pop(0)
        if a == "--runs": runs = int(args.pop(0))
        elif a == "--exe": exe = args.pop(0)
        elif a == "--threads": more = ["threads"]
        else: names.append(a)
    if exe is None:
        exe = os.path.join(".blood", "phys3_speed.exe")
        subprocess.run(["blood", "build", "phys3_check.speed.main", "-o", exe], check=True, stdout=subprocess.DEVNULL)
    exe = os.path.abspath(exe)
    print(f"{'workload':9}{'median ms':>10}{'p95 ms':>8}{'Mcycles':>9}{'spread':>8}  allocs in the second half, digest")
    for name in names or ["fall", "stand", "rain", "rest"]:
        rows = []
        for _ in range(runs):
            words, all_cycles = run(exe, name, "0", *more)
            f = dict(zip(words[1::2], words[2::2]))
            steps = int(f["steps"])
            _, base = run(exe, name, "1", *more)
            rows.append((float(f["median_us"]) / 1000, float(f["p95_us"]) / 1000, (all_cycles - base) / max(steps - 1, 1) / 1e6, f))
        if len({r[3]["digest"] for r in rows}) != 1:
            sys.exit(f"{name}: the runs ended in different states.")
        mid = [statistics.median(r[i] for r in rows) for i in range(3)]
        spread = (max(r[2] for r in rows) - min(r[2] for r in rows)) / mid[2] * 100
        f = rows[0][3]
        parts = " ".join(f"{k} {statistics.median(float(r[3].get(k + '_us', 0)) for r in rows) / 1000:.2f}" for k in PARTS)
        print(f"{name:9}{mid[0]:10.2f}{mid[1]:8.2f}{mid[2]:9.2f}{spread:7.1f}%  {f['allocs_second_half']}, {f['digest']}\n          {parts}")


main()
