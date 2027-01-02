"""Build controlled Last light sea views from an existing browser workspace.

Only generated source copies change, and they are restored even if a build fails.
Run the matching sea-horizon-prove.mjs against each resulting phase directory.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected one fixture marker: {old}")
    return text.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generated", type=Path, help="generated workspace, e.g. build/.web/last_light")
    parser.add_argument("delivery", type=Path, help="browser delivery, e.g. build/web/last_light")
    parser.add_argument("output", type=Path)
    parser.add_argument("--unlit-control", action="store_true", help="replace only the mean lighting with the old unlit body")
    parser.add_argument("--blood", default=os.environ.get("BLOOD", "blood"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    generated, delivery, out = (p.resolve() for p in (args.generated, args.delivery, args.output))
    if out == delivery or delivery in out.parents:
        parser.error("output must be outside the delivery directory")
    out.mkdir(parents=True, exist_ok=True)
    paths = [generated / p for p in [
        "examples/last_light/game.blood", "tools/probe/probe.blood",
        "engine/liquid/sea_draw.blood", "engine/liquid/look.blood",
        "engine/liquid/shaders.blood", "engine/wgpu/web.blood",
    ]]
    saved = {p: p.read_bytes() for p in paths}
    patches = [
        ("liquid.Sea { level: -0.75 }", "liquid.Sea { level: -0.75, wind: 0.0 }"),
        ("scene.look(at.add(math.Vec3.new(0.0, 7.5, 10.0)), at.add(math.Vec3.new(0.0, 0.0, -1.7)))",
         "scene.look(math.Vec3.new(0.0, 65536.0, 0.0), math.Vec3.new(0.0, -0.75, 1000000.0))"),
        ("scene.sky.fog = if trip.rain { 0.16 } else { 0.04 }", "scene.sky.fog = 0.0"),
    ]
    game = saved[paths[0]].decode()
    for old, new in patches:
        game = replace_once(game, old, new)
    probe = replace_once(saved[paths[1]].decode(), "air.Outdoors(air.Options { tier: .Low }), ", "")
    probe = replace_once(probe, "{ w, _ => screen.show(w.front.ui)",
                         "{ w, _ =>\n        lens.Camera.set_look(lens.Look.plain())\n        screen.show(w.front.ui)")
    bank = (root / "engine/wgpu/web_liquid.blood").read_text(encoding="utf8")
    entries = {m[1]: m[2] for line in bank.splitlines() if (m := re.match(r'\s*"([^"]+)" => (.*)', line))}
    if args.unlit_control:
        slang = os.environ.get("SLANGC") or shutil.which("slangc")
        if not slang:
            slang = str(root / "tools/shaders/slang" / ("slangc.exe" if os.name == "nt" else "slangc"))
        source = root / "engine/liquid/shaders/sea_draw.slang"
        text = source.read_text(encoding="utf8")
        brace = text.index("{", text.index("float4 sea_mean("))
        end, depth = brace + 1, 1
        while depth:
            depth += (text[end] == "{") - (text[end] == "}")
            end += 1
        unlit = text[:brace] + """{
    float4 fog = veil_before(air, uv, distance);
    return float4(min(material.color_rough.rgb * frame.expose.x * fog.a + fog.rgb, 60000), 1);
}""" + text[end:]
        mirror, seen = out / "unlit-source", set()

        def copy_source(path):
            path = path.resolve()
            if path in seen:
                return
            seen.add(path)
            content = unlit if path == source else path.read_text(encoding="utf8")
            target = mirror / path.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf8")
            for include in re.findall(r'^\s*#include "([^"]+)"', content, re.M):
                dependency = path.parent / include
                if not dependency.exists():
                    dependency = root / "tools/shaders/include" / include
                copy_source(dependency)

        copy_source(source)
        for entry in ["liquid_sea_mean_fs", "liquid_sea_horizon_fs"]:
            output = mirror / (entry + ".wgsl")
            subprocess.run([slang, str(mirror / source.relative_to(root)), "-I", str(mirror / "tools/shaders/include"),
                            "-DSACK_WGSL=1", "-matrix-layout-column-major", "-O2", "-warnings-as-errors", "all",
                            "-target", "wgsl", "-fp-mode", "precise", "-entry", entry, "-stage", "fragment", "-o", str(output)], check=True)
            code = "\n".join(line if "@location(" in line or "@builtin(" in line else re.sub(r"@interpolate\([^)]*\)", "", line)
                             for line in output.read_text(encoding="utf8").splitlines()) + "\n"
            entries[entry] = "(" + json.dumps(code) + ', "")'
    lines = []
    for line in saved[paths[-1]].decode().splitlines():
        match = re.match(r'(\s*)"liquid\.([^"]+)" => (.*)', line)
        if match:
            line = match[1] + '"liquid.' + match[2] + '" => ' + entries[match[2]]
        lines.append(line)
    phases = [("day", 12.0, 1.0), ("sunset", 18.5, 1.0), ("night", 0.0, 8.0)]
    try:
        paths[1].write_text(probe, encoding="utf8")
        for path in paths[2:5]:
            shutil.copyfile(root / path.relative_to(generated), path)
        paths[-1].write_text("\n".join(lines) + "\n", encoding="utf8")
        for phase, hour, exposure in phases:
            marker = "scene.day(18.5 + 2.4 * std.f32.min(trip.seconds / LIMIT, 1.0), sack.Almanac { latitude: 35.0, night: 1.0 })"
            paths[0].write_text(replace_once(game, marker,
                f"scene.day({hour}, sack.Almanac {{ latitude: 35.0, night: 1.0 }})\n    scene.exposure = {exposure}"), encoding="utf8")
            wasm = "game-high-" + phase + ".wasm"
            with (out / (phase + "-build.log")).open("w", encoding="utf8") as log:
                subprocess.run([args.blood, "build", "sack_probe.main", "--release", "--opt", "s", "--target",
                                "wasm32-unknown-unknown", "--emit", "cdylib", "-o", wasm], cwd=generated,
                               check=True, stdout=log, stderr=subprocess.STDOUT)
            target = out / phase
            shutil.copytree(delivery, target, dirs_exist_ok=True)
            shutil.copyfile(generated / wasm, target / "game.wasm")
            print("built", phase, flush=True)
        (out / "view.json").write_text(json.dumps({
            "camera": [0, 65536, 0], "target": [0, -0.75, 1000000], "wind": 0,
            "air": "ordinary sky, no Outdoors fog volume", "look": "lens.Look.plain()",
            "phases": phases, "unlitControl": args.unlit_control, "sourcePatches": patches,
            "shaderBankSha256": hashlib.sha256(bank.encode()).hexdigest(),
        }, indent=2) + "\n", encoding="utf8")
    finally:
        for path, content in saved.items():
            path.write_bytes(content)


if __name__ == "__main__":
    main()
