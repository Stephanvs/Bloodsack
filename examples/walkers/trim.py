"""Makes a small GLB from a large one: some of its animations, and only the meshes that are kept.

Usage: python -I examples/walkers/trim.py IN.glb OUT.glb --clips NAME,NAME --drop NODE,NODE

`rogue.glb` was made from KayKit's Rogue.glb with
  --clips Idle,Walking_A,Running_A,Jump_Full_Short,Cheer,1H_Melee_Attack_Chop
  --drop Knife_Offhand,1H_Crossbow,2H_Crossbow,Knife,Throwable
Nodes keep their numbers. A dropped node loses its mesh and stays in the tree. The numbers of the kept
accessors are copied as they are. See `examples/walkers/assets/SOURCE.md`.
"""
import json
import struct
import sys


def read(path):
    data = open(path, "rb").read()
    magic, version, _ = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        sys.exit("not a GLB file of version 2")
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    m = struct.unpack_from("<I", data, 20 + n)[0]
    return doc, data[28 + n:28 + n + m]


def main():
    args = sys.argv[1:]
    clips = args[args.index("--clips") + 1].split(",")
    drop = args[args.index("--drop") + 1].split(",")
    doc, blob = read(args[0])
    out = {k: doc[k] for k in ("asset", "scene", "scenes", "materials", "textures", "samplers") if k in doc}
    out["asset"] = {"version": "2.0", "generator": doc["asset"].get("generator", "") + ", cut by trim.py"}
    binary = bytearray()
    views, accessors, moved = [], [], {}

    def keep_view(i):
        v = dict(doc["bufferViews"][i])
        while len(binary) % 4:
            binary.append(0)
        at = v.get("byteOffset", 0)
        v["byteOffset"] = len(binary)
        binary.extend(blob[at:at + v["byteLength"]])
        views.append(v)
        return len(views) - 1

    def keep(i):
        if i not in moved:
            a = dict(doc["accessors"][i])
            a["bufferView"] = keep_view(a["bufferView"])
            accessors.append(a)
            moved[i] = len(accessors) - 1
        return moved[i]

    meshes, nodes = [], []
    for node in doc["nodes"]:
        node = dict(node)
        if "mesh" in node:
            if node["name"] in drop:
                del node["mesh"]
            else:
                mesh = json.loads(json.dumps(doc["meshes"][node["mesh"]]))
                for p in mesh["primitives"]:
                    p["attributes"] = {k: keep(a) for k, a in p["attributes"].items()}
                    p["indices"] = keep(p["indices"])
                meshes.append(mesh)
                node["mesh"] = len(meshes) - 1
        nodes.append(node)
    skins = []
    for s in doc["skins"]:
        skins.append({**s, "inverseBindMatrices": keep(s["inverseBindMatrices"])})
    found = {a["name"]: a for a in doc["animations"]}
    animations = []
    for name in clips:
        a = found[name]
        samplers = [{**s, "input": keep(s["input"]), "output": keep(s["output"])} for s in a["samplers"]]
        animations.append({"name": name, "channels": a["channels"], "samplers": samplers})
    images = [{**i, "bufferView": keep_view(i["bufferView"])} for i in doc.get("images", [])]
    out.update(nodes=nodes, meshes=meshes, skins=skins, animations=animations, images=images, accessors=accessors, bufferViews=views)
    while len(binary) % 4:
        binary.append(0)
    out["buffers"] = [{"byteLength": len(binary)}]
    text = json.dumps(out, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 28 + len(text) + len(binary)
    with open(args[1], "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0") + binary)
    print(f"{args[1]}: {total} bytes, {len(animations)} clips, {len(meshes)} meshes")


main()
