"""Summarize repeated first-use JSON records without discarding delayed pipeline events."""

import argparse
import csv
import html
import json
from pathlib import Path
from statistics import median


BACKENDS = ("Backend.Direct3d12", "Backend.Vulkan", "Backend.NativeVulkan")
LABELS = ("SDL D3D12", "SDL Vulkan", "Native Vulkan")


def summarize(rows):
    result = []
    for name in dict.fromkeys(r["name"] for r in rows):
        for backend in BACKENDS:
            group = [r for r in rows if r["name"] == name and r["backend"] == backend]
            if not group:
                raise ValueError(f"missing backend {backend} for {name}")
            made = lambda r: r["first"]["made"]["graphics"] + r["first"]["made"]["computes"]
            creation_ms = lambda r: (r["first"]["made"]["ns"] + sum(e["made"]["ns"] for e in r["events"])) / 1e6
            out = {"name": name, "backend": backend.removeprefix("Backend."), "runs": len(group)}
            for key, values in {
                "baseline_ms": [r["baseline_ms"] for r in group],
                "first_ms": [r["first"]["total"] for r in group],
                "first_cpu_ms": [r["first"]["cpu"] for r in group],
                "warm_ms": [r["warm_ms"] for r in group],
                "warm_cpu_ms": [r["warm_cpu_ms"] for r in group],
                "peak_ms": [r["largest_ms"] for r in group],
                "creation_ms": [creation_ms(r) for r in group],
                "startup_ms": [r["startup_ms"] for r in group],
                "startup_pipelines": [r["startup_pipelines"] for r in group],
                "first_pipelines": [made(r) for r in group],
                "later_pipelines": [r["later_pipelines"] for r in group],
            }.items():
                out[key] = median(values)
            out["first_min_ms"] = min(r["first"]["total"] for r in group)
            out["first_max_ms"] = max(r["first"]["total"] for r in group)
            out["peak_max_ms"] = max(r["largest_ms"] for r in group)
            out["creation_max_ms"] = max(creation_ms(r) for r in group)
            out["later_frames"] = ",".join(str(f) for f in sorted({e["frame"] for r in group for e in r["events"]}))
            result.append(out)
    ranks = sorted({r["name"] for r in result}, key=lambda name: max(r["first_ms"] for r in result if r["name"] == name), reverse=True)
    return sorted(result, key=lambda r: (ranks.index(r["name"]), BACKENDS.index("Backend." + r["backend"])))


def chart(summary):
    names = list(dict.fromkeys(r["name"] for r in summary))[:10]
    maximum = max(r["first_ms"] for r in summary)
    content = []
    for name in names:
        bars = []
        for index, row in enumerate(r for r in summary if r["name"] == name):
            bars.append(f'<div class="line"><span>{LABELS[index]}</span><div class="track"><i style="width:{row["first_ms"] / maximum * 100:.2f}%;background:var(--chart-{index + 1})"></i></div><b>{row["first_ms"]:.1f}</b></div>')
        content.append(f'<section><strong>{html.escape(name)}</strong>{"".join(bars)}</section>')
    return '''<!doctype html><html><head><meta charset="utf-8"><style>
    body{color:var(--foreground);font-family:var(--font-sans);margin:0}
    p{color:var(--muted-foreground);font-size:13px;margin:0 0 16px}
    main{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px 24px}
    section strong{display:block;font-size:14px;margin-bottom:6px}
    .line{display:flex;align-items:center;gap:8px;font-size:11px;margin:4px 0}
    .line span{width:82px;flex-shrink:0}.track{height:8px;background:var(--secondary);flex:1;border-radius:4px}
    i{display:block;height:8px;border-radius:4px}b{width:38px;text-align:right;font-family:var(--font-mono)}
    </style></head><body><p>First feature frame, milliseconds. Median of three fresh-device runs; vendor cache retained. Ten slowest cases, ranked by their slowest backend.</p><main>''' + "".join(content) + "</main></body></html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--chart", type=Path)
    args = parser.parse_args()
    rows = [r for path in args.inputs for r in json.loads(path.read_text(encoding="utf-8"))]
    summary = summarize(rows)
    with args.csv.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    lines = ["| Feature | SDL D3D12 | SDL Vulkan | Native Vulkan | New pipelines |", "|---|---:|---:|---:|---:|"]
    for name in dict.fromkeys(r["name"] for r in summary):
        group = [r for r in summary if r["name"] == name]
        counts = {int(r["first_pipelines"] + r["later_pipelines"]) for r in group}
        count = "/".join(str(n) for n in sorted(counts))
        cells = " | ".join(f'{r["first_ms"]:.3f} / {r["warm_ms"]:.3f}' for r in group)
        lines.append(f"| {name} | {cells} | {count} |")
    args.table.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if args.chart:
        args.chart.write_text(chart(summary), encoding="utf-8")
    print(f"{len(rows)} measurements, {len(summary)} feature/backend groups")


if __name__ == "__main__":
    main()
