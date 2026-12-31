"""Capture the same three games on desktop systems, then compare their read-back pictures.

python tools/platform/games.py OUTPUT [--against WINDOWS_OUTPUT] [--window]
Needs the pinned Blood on PATH; Linux also needs build-sdl.sh first. No image library is needed.
Each game takes three fixed steps. --window also presents two frames of a small cube window.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
GAMES = (
    ("swarm", "first_light.cli.swarm.main", []),
    ("harbour", "harbour.main", []),
    ("cube", "first_light.cli.main", ["--size", "320x180"]),
)


def png(path):
    try:
        return png_pixels(path)
    except (struct.error, zlib.error) as error:
        raise ValueError(f"{path}: damaged PNG: {error}") from error


def png_pixels(path):
    """Read an RGB/RGBA, non-interlaced, eight-bit PNG, checking its checksums and row filters."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: no PNG signature")
    at, packed, header = 8, bytearray(), None
    while at < len(data):
        n = struct.unpack_from(">I", data, at)[0]
        kind, payload = data[at + 4:at + 8], data[at + 8:at + 8 + n]
        crc = struct.unpack_from(">I", data, at + 8 + n)[0]
        if zlib.crc32(kind + payload) != crc:
            raise ValueError(f"{path}: damaged {kind!r} chunk")
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", payload)
        if kind == b"IDAT":
            packed.extend(payload)
        at += n + 12
        if kind == b"IEND":
            break
    if header is None:
        raise ValueError(f"{path}: no PNG header")
    w, h, depth, color, compression, filtering, interlace = header
    if depth != 8 or color not in (2, 6) or compression or filtering or interlace or not w or not h:
        raise ValueError(f"{path}: expected a non-interlaced RGB/RGBA eight-bit PNG")
    channels = 3 if color == 2 else 4
    stride = w * channels
    raw = zlib.decompress(packed)
    if len(raw) != h * (stride + 1):
        raise ValueError(f"{path}: incomplete PNG rows")
    previous, rgb = bytearray(stride), bytearray()
    for y in range(h):
        start = y * (stride + 1)
        method, row = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        if method > 4:
            raise ValueError(f"{path}: unknown PNG row filter {method}")
        for i in range(stride):
            left = row[i - channels] if i >= channels else 0
            above = previous[i]
            corner = previous[i - channels] if i >= channels else 0
            predictor = 0
            if method == 1:
                predictor = left
            elif method == 2:
                predictor = above
            elif method == 3:
                predictor = (left + above) // 2
            elif method == 4:
                p = left + above - corner
                distances = (abs(p - left), abs(p - above), abs(p - corner))
                predictor = (left, above, corner)[distances.index(min(distances))]
            row[i] = (row[i] + predictor) & 255
        for x in range(w):
            rgb.extend(row[x * channels:x * channels + 3])
        previous = row
    return w, h, rgb


def compare(actual, reference):
    a, b = png(actual), png(reference)
    if a[:2] != b[:2]:
        raise ValueError(f"different picture sizes: {a[:2]} and {b[:2]}")
    differences = [abs(x - y) for x, y in zip(a[2], b[2])]
    mean = sum(differences) / len(differences)
    changed = sum(max(differences[i:i + 3]) > 12 for i in range(0, len(differences), 3)) / (a[0] * a[1])
    if mean > 2.0 or changed > 0.02:
        raise ValueError(f"pictures differ: mean RGB error {mean:.4f}, pixels over 12 {changed:.4%}")
    # Only the reference defines edges: a broken render cannot hide its new edges from this check.
    # Take neighbours of a strong colour change too, because rasterisers place coverage differently.
    width, height, rgb = b
    edges = bytearray(width * height)
    flat = bytearray(width * height)
    for y in range(height):
        for x in range(width):
            i = y * width + x
            colour = rgb[i * 3:i * 3 + 3]
            flat[i] = all(rgb[(yy * width + xx) * 3:(yy * width + xx) * 3 + 3] == colour
                          for yy in range(max(0, y - 1), min(height, y + 2))
                          for xx in range(max(0, x - 1), min(width, x + 2)))
            for dx, dy in ((1, 0), (0, 1)):
                nx, ny = x + dx, y + dy
                if nx >= width or ny >= height:
                    continue
                j = ny * width + nx
                if max(abs(rgb[i * 3 + c] - rgb[j * 3 + c]) for c in range(3)) > 24:
                    for point in (i, j):
                        px, py = point % width, point // width
                        for yy in range(max(0, py - 1), min(height, py + 2)):
                            for xx in range(max(0, px - 1), min(width, px + 2)):
                                edges[yy * width + xx] = 1
    result = {"mean_rgb_error": mean, "pixels_over_12": changed}
    flat_indices = [i for i in range(width * height) if flat[i] and not edges[i]]
    flat_error = max((max(differences[i * 3:i * 3 + 3]) for i in flat_indices), default=0)
    result['flat_interiors'] = {'pixels': len(flat_indices), 'max_channel_error': flat_error}
    # 0.1 * 255 is the rounding boundary 25.5: Swarm's flat background is (26,26,36) on
    # Vulkan and (25,25,36) on Metal. Permit one byte only on a uniform 3x3 reference area,
    # outside the edge band. A two-byte change there still fails, even on one pixel.
    if flat_error > 1:
        raise ValueError(f'flat interior differs: largest channel error {flat_error}, limit 1')
    flat_rounding = sum(sum(differences[i * 3:i * 3 + 3]) for i in flat_indices)
    for region, selected in (("interior", 0), ("edges", 1)):
        indices = [i for i in range(width * height) if edges[i] == selected]
        if not indices:
            continue
        error = sum(sum(differences[i * 3:i * 3 + 3]) for i in indices) / (3 * len(indices))
        over = sum(max(differences[i * 3:i * 3 + 3]) > 12 for i in indices) / len(indices)
        result[region] = {"pixels": len(indices), "mean_rgb_error": error, "pixels_over_12": over}
        checked_error = error
        if region == 'interior':
            checked_error -= flat_rounding / (3 * len(indices))
            result[region]['mean_rgb_error_beyond_flat_rounding'] = checked_error
        mean_limit, fraction_limit = (0.5, 0.001) if region == "interior" else (8.0, 0.10)
        if checked_error > mean_limit or over > fraction_limit:
            raise ValueError(f"{region} differs: mean RGB error beyond flat rounding {checked_error:.4f}, pixels over 12 {over:.4%}")
    return result


def capture_game(output, name, entry, extra, env):
    exe = output / (name + (".exe" if os.name == "nt" else ""))
    picture = output / f"{name}.png"
    picture.unlink(missing_ok=True)
    subprocess.run(["blood", "build", entry, "-o", str(exe)], cwd=ROOT, check=True, env=env)
    if name == "cube" and sys.platform != "darwin":
        extra = [*extra, "--backend", "vulkan"]
    words = [str(exe), "--offscreen", "--frames", "3", "--png", str(picture), *extra]
    subprocess.run(words, cwd=ROOT, check=True, env=env, timeout=60)
    width, height, rgb = png(picture)
    if max(rgb) - min(rgb) < 16 or len(set(zip(rgb[0::3], rgb[1::3], rgb[2::3]))) < 8:
        raise ValueError(f"{name}: the picture has no scene")
    return {"size": [width, height], "fixed_steps": 3}


def capture(output, against=None, window=False):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, SDL_GPU_DRIVER="metal" if sys.platform == "darwin" else "vulkan", SDL_AUDIO_DRIVER="dummy")
    results = {}
    failed = []
    for name, entry, extra in GAMES:
        result = {"entry": entry, "backend": env["SDL_GPU_DRIVER"], "commit": env.get("GITHUB_SHA", "")}
        try:
            result.update(capture_game(output, name, entry, extra, env))
            result["status"] = "passed"
            print(f"PASS {name}: {result['size']}, 3 fixed steps", flush=True)
            if against:
                result["comparison"] = compare(output / f"{name}.png", against / f"{name}.png")
                print(f"PASS {name} compared: {json.dumps(result['comparison'])}", flush=True)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            result.update(status="failed", error=str(error))
            failed.append(name)
            print(f"FAIL {name}: {error}", file=sys.stderr, flush=True)
        results[name] = result
        (output / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if window:
        # A visible run must be explicitly requested. Use the actual display driver, never force one.
        env.pop("SDL_VIDEODRIVER", None)
        cube = output / ("cube.exe" if os.name == "nt" else "cube")
        extra = [] if sys.platform == "darwin" else ["--backend", "vulkan"]
        subprocess.run([str(cube), "--frames", "2", "--size", "320x180", *extra],
                       cwd=ROOT, check=True, env=env, timeout=20)
        print("PASS desktop presentation: 320x180, 2 frames", flush=True)
    if failed:
        raise ValueError(f"captures failed: {', '.join(failed)}; every game was attempted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--against", type=Path)
    parser.add_argument("--window", action="store_true")
    args = parser.parse_args()
    capture(args.output, args.against, args.window)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        sys.exit(1)
