"""Plot the silent CSV from muffle_report.main; requires Matplotlib. Writes PNG, never audio."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

source = Path(sys.argv[1])
target = Path(sys.argv[2])
rows = list(csv.DictReader(source.open()))
colors = ['#505b66', '#147e9a', '#b46b13', '#a44250']
fig, ax = plt.subplots(figsize=(10.2, 5.4), layout='constrained')
for depth, color in zip(sorted({float(r['metres']) for r in rows}), colors):
    subset = [r for r in rows if float(r['metres']) == depth]
    x = [float(r['hz']) for r in subset]
    y = [float(r['measured_db']) for r in subset]
    theory = [float(r['formula_db']) for r in subset]
    ax.semilogx(x, theory, color=color, linewidth=1.5, label=f'{depth:g} m equivalent solid')
    ax.semilogx(x, y, 'o', color=color, markersize=3.5, markerfacecolor='white', markeredgewidth=0.9)
worst = max(abs(float(r['measured_db']) - float(r['formula_db'])) for r in rows)
ax.set(xlabel='Frequency (Hz)', ylabel='Magnitude relative to clear (dB)', xlim=(60, 18000), ylim=(-80, 2),
       title='Wall thickness lowers volume and high frequencies')
ax.set_xticks([60, 100, 300, 1000, 3000, 10000, 18000], labels=['60', '100', '300', '1,000', '3,000', '10,000', '18,000'])
ax.grid(which='major', alpha=0.25)
ax.legend(loc='center left', bbox_to_anchor=(0.01, 0.5), frameon=False)
ax.text(0.02, 0.07, f'Lines: bilinear Butterworth formula + wall gain\nCircles: actual 48 kHz mixer output, {len(rows)} points\nMaximum difference: {worst:.2g} dB; no audio device',
        transform=ax.transAxes, fontsize=8.5, verticalalignment='bottom', horizontalalignment='left',
        bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))
fig.savefig(target, dpi=180)
print(f'Wrote {target}; {len(rows)} measured points; largest error {worst:.6g} dB')
