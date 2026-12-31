"""Compare `phys3_check.main -- seeds FIRST COUNT` CSVs: old, new, and old on disjoint seeds."""
import csv
from pathlib import Path
import sys


def load(name):
    with Path(name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def distance(a, b):
    """Largest distance between the two empirical cumulative distributions."""
    return max(abs(sum(x <= at for x in a) / len(a) - sum(x <= at for x in b) / len(b))
               for at in sorted(set(a + b)))


def summary(values):
    values = sorted(values)
    return f'{values[len(values) // 2]:.3f}, {sum(values) / len(values):.3f}, {values[-1]:.3f}'


def main():
    old, new, other = (load(name) for name in sys.argv[1:])
    assert old and len(old) == len(new) == len(other)
    assert [r['seed'] for r in old] == [r['seed'] for r in new]
    assert not {r['seed'] for r in old} & {r['seed'] for r in other}
    print('| Measure | Old: median, mean, worst | New: median, mean, worst | Old, other seeds: median, mean, worst | Distribution distance: change, other seeds |')
    print('|---|---|---|---|---|')
    for key in list(old[0])[1:]:
        # A capped rest time is a lower bound. Keep it at the limit for summaries and say so below.
        samples = [[float(r[key].removeprefix('>')) for r in rows] for rows in (old, new, other)]
        a, b, c = samples
        print(f'| {key} | {summary(a)} | {summary(b)} | {summary(c)} | {distance(a, b):.3f}, {distance(a, c):.3f} |')
    capped = [sum(r['rest_seconds'].startswith('>') for r in rows) for rows in (old, new, other)]
    print(f'\nRuns still awake after 40 s (old, new, other): {capped}. Capped times count as 40 s, so their means are lower bounds.')
    print('Distribution distance is descriptive, not a significance test. Compare its size with the disjoint baseline sample; also inspect energy, rest, and the tails.')


if __name__ == '__main__':
    main()
