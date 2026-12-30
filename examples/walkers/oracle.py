"""Works out joint matrices and skinned vertices of a glTF file, on its own.

Usage: python -I examples/walkers/oracle.py [--check]

It is written from the glTF 2.0 specification (sections 3.7.3 skins, 3.11 animations and appendix C
interpolation), in 64-bit numbers, and shares no code with the engine. It writes
`examples/walkers/golden/*.txt`, which the tests of `examples/walkers` compare the engine with. With
--check it only says whether those files are what it computes.

A line `j CLIP TIME JOINT` holds the 12 numbers of the top three rows of
`global transform of the joint * inverse bind matrix`. A line `v CLIP TIME VERTEX` holds a skinned vertex
of the first primitive with a skin.
"""
import json
import math
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).parent
FILES = {
    "rogue": [("Idle", [0.0, 0.41]), ("Walking_A", [0.0, 0.2, 0.615]), ("Running_A", [0.137, 0.5]), ("Jump_Full_Short", [0.3, 1.1]), ("1H_Melee_Attack_Chop", [0.45, 1.0666666])],
    "made": [("walk", [0.0, 0.013, 0.33, 0.99]), ("reach", [0.0, 0.1, 0.2, 0.4, 0.55, 0.83, 1.0]), ("poses", [0.0, 0.29, 0.3, 0.55, 0.7])],
}
SIZE = {5120: ("b", 1, 127.0), 5121: ("B", 1, 255.0), 5122: ("h", 2, 32767.0), 5123: ("H", 2, 65535.0), 5125: ("I", 4, 1.0), 5126: ("f", 4, 1.0)}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Gltf:
    def __init__(self, path):
        data = path.read_bytes()
        n = struct.unpack_from("<I", data, 12)[0]
        self.doc = json.loads(data[20:20 + n])
        self.blob = data[28 + n:]
        self.parent = {}
        for i, node in enumerate(self.doc["nodes"]):
            for c in node.get("children", []):
                self.parent[c] = i

    def accessor(self, i):
        a = self.doc["accessors"][i]
        v = self.doc["bufferViews"][a["bufferView"]]
        code, size, top = SIZE[a["componentType"]]
        wide = WIDTH[a["type"]]
        step = v.get("byteStride", size * wide)
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        rows = [struct.unpack_from(f"<{wide}{code}", self.blob, at + k * step) for k in range(a["count"])]
        if a.get("normalized"):
            rows = [tuple(max(x / top, -1.0) for x in r) for r in rows]
        return rows


def normal(q):
    n = math.sqrt(sum(x * x for x in q))
    return tuple(x / n for x in q)


def slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = tuple(-x for x in b), -d
    if d > 1 - 1e-12:
        return normal(tuple(x + (y - x) * t for x, y in zip(a, b)))
    w = math.acos(min(d, 1.0))
    s = math.sin(w)
    return tuple((math.sin((1 - t) * w) * x + math.sin(t * w) * y) / s for x, y in zip(a, b))


def sample(times, values, how, turns, t):
    """Appendix C of the specification."""
    cubic = how == "CUBICSPLINE"
    key = (lambda k: values[3 * k + 1]) if cubic else (lambda k: values[k])
    if t <= times[0]:
        return key(0)
    if t >= times[-1]:
        return key(len(times) - 1)
    k = max(i for i in range(len(times)) if times[i] <= t)
    span = times[k + 1] - times[k]
    u = (t - times[k]) / span
    if how == "STEP":
        return key(k)
    if how == "LINEAR":
        if turns:
            return slerp(normal(key(k)), normal(key(k + 1)), u)
        return tuple(a + (b - a) * u for a, b in zip(key(k), key(k + 1)))
    h = (2 * u**3 - 3 * u**2 + 1, span * (u**3 - 2 * u**2 + u), -2 * u**3 + 3 * u**2, span * (u**3 - u**2))
    out = tuple(h[0] * a + h[1] * b + h[2] * c + h[3] * d for a, b, c, d in zip(key(k), values[3 * k + 2], key(k + 1), values[3 * k + 3]))
    return normal(out) if turns else out


def matrix(t, r, s):
    x, y, z, w = normal(r)
    m = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    return [[m[i][k] * s[k] for k in range(3)] + [t[i]] for i in range(3)] + [[0.0, 0.0, 0.0, 1.0]]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def pose(g, clip, t):
    """The global matrix of every node."""
    nodes = g.doc["nodes"]
    local = [{"translation": n.get("translation", [0, 0, 0]), "rotation": n.get("rotation", [0, 0, 0, 1]), "scale": n.get("scale", [1, 1, 1])} for n in nodes]
    for c in clip["channels"]:
        s = clip["samplers"][c["sampler"]]
        path = c["target"]["path"]
        times = [x[0] for x in g.accessor(s["input"])]
        local[c["target"]["node"]][path] = sample(times, g.accessor(s["output"]), s.get("interpolation", "LINEAR"), path == "rotation", t)
    done = {}

    def at(i):
        if i not in done:
            m = matrix(local[i]["translation"], local[i]["rotation"], local[i]["scale"])
            done[i] = mul(at(g.parent[i]), m) if i in g.parent else m
        return done[i]

    return [at(i) for i in range(len(nodes))]


def number(x):
    return f"{x + 0.0:.7g}" if abs(x) > 5e-9 else "0"


def lines(name):
    g = Gltf(HERE / "assets" / f"{name}.glb")
    skin = g.doc["skins"][0]
    binds = [[[m[c * 4 + r] for c in range(4)] for r in range(4)] for m in g.accessor(skin["inverseBindMatrices"])]
    node = next(n for n in g.doc["nodes"] if n.get("skin") == 0)
    prim = g.doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]
    places, joints, weights = (g.accessor(prim[k]) for k in ("POSITION", "JOINTS_0", "WEIGHTS_0"))
    out = []
    for clip_name, times in FILES[name]:
        clip = next(a for a in g.doc["animations"] if a["name"] == clip_name)
        for t in times:
            # The engine is asked for a 32-bit moment, and a key at 0.3 is at the 32-bit 0.3 too.
            world = pose(g, clip, struct.unpack("<f", struct.pack("<f", t))[0])
            moved = [mul(world[n], binds[k]) for k, n in enumerate(skin["joints"])]
            for k, m in enumerate(moved):
                out.append(f"j {clip_name} {t} {k} " + " ".join(number(m[r][c]) for r in range(3) for c in range(4)))
            for v in range(0, len(places), max(len(places) // 12, 1)):
                p = (*places[v], 1.0)
                total = sum(weights[v])
                q = [sum(weights[v][i] / total * sum(moved[joints[v][i]][r][c] * p[c] for c in range(4)) for i in range(4)) for r in range(3)]
                out.append(f"v {clip_name} {t} {v} " + " ".join(number(x) for x in q))
    return "\n".join(out) + "\n"


def main():
    same = True
    for name in FILES:
        path = HERE / "golden" / f"{name}.txt"
        text = lines(name)
        if "--check" in sys.argv:
            ok = path.exists() and path.read_text() == text
            same = same and ok
            print(f"{path.name}: {'as computed' if ok else 'differs'}")
        else:
            path.write_text(text, newline="\n")
            print(f"{path.name}: {text.count(chr(10))} lines")
    sys.exit(0 if same else 1)


main()
