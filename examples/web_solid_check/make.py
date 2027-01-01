"""Generate this fixture's tiny original glTF assets with only the Python standard library."""
import base64
import json
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).parent / 'assets'


def png():
    raw = b''.join(b'\0' + b''.join(bytes((80, 190, 80, 255 if (x // 2 + y // 2) % 2 else 0)) for x in range(16)) for y in range(16))
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', 16, 16, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def model(kind):
    data = bytearray()
    doc = {'asset': {'version': '2.0'}, 'bufferViews': [], 'accessors': []}
    def values(items, fmt, typ, component):
        while len(data) % 4:
            data.append(0)
        offset = len(data)
        flat = [v for item in items for v in item] if isinstance(items[0], tuple) else items
        data.extend(struct.pack('<' + fmt * len(flat), *flat))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(data) - offset})
        access = len(doc['accessors'])
        doc['accessors'].append({'bufferView': view, 'componentType': component, 'count': len(items), 'type': typ})
        return access
    positions, normals, uvs, indices = [], [], [], []
    for normal, corners in [
        ((0, 0, 1), [(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]),
        ((0, 0,-1), [(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)]),
        ((1, 0, 0), [(1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)]),
        ((-1,0, 0), [(-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)]),
        ((0, 1, 0), [(-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)]),
        ((0,-1, 0), [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)])]:
        start = len(positions)
        positions.extend(tuple(v * .5 for v in p) for p in corners)
        normals.extend([normal] * 4)
        uvs.extend([(0,1),(1,1),(1,0),(0,0)])
        indices.extend(start + i for i in [0,1,2,0,2,3])
    attributes = {'POSITION': values(positions, 'f', 'VEC3', 5126), 'NORMAL': values(normals, 'f', 'VEC3', 5126), 'TEXCOORD_0': values(uvs, 'f', 'VEC2', 5126)}
    index = values(indices, 'H', 'SCALAR', 5123)
    material = {'pbrMetallicRoughness': {'baseColorFactor': [0.85,0.65,0.18,1], 'metallicFactor': 0, 'roughnessFactor': .45}}
    doc['nodes'] = [{'mesh': 0}]
    if kind == 'cut':
        material.update(doubleSided=True, alphaMode='MASK', alphaCutoff=.5)
        material['pbrMetallicRoughness']['baseColorFactor'] = [1,1,1,1]
        material['pbrMetallicRoughness']['baseColorTexture'] = {'index': 0}
        doc['images'] = [{'uri': 'data:image/png;base64,' + base64.b64encode(png()).decode()}]
        doc['textures'] = [{'source': 0}]
    if kind == 'skin':
        attributes['JOINTS_0'] = values([(int(p[1] > 0),0,0,0) for p in positions], 'H', 'VEC4', 5123)
        attributes['WEIGHTS_0'] = values([(1,0,0,0)] * len(positions), 'f', 'VEC4', 5126)
        doc['nodes'] = [{'mesh': 0, 'skin': 0}, {'name': 'base'}, {'name': 'top'}]
        doc['skins'] = [{'joints': [1,2]}]
    if kind == 'glass':
        material.update(doubleSided=True, extensions={'KHR_materials_transmission': {'transmissionFactor': .9}})
        material['pbrMetallicRoughness'].update(baseColorFactor=[.7,.9,1,1], roughnessFactor=.08)
        doc['extensionsUsed'] = ['KHR_materials_transmission']
    if kind == 'mirror':
        material['pbrMetallicRoughness'].update(baseColorFactor=[.7,.75,.8,1], metallicFactor=1, roughnessFactor=.08)
    doc.update(materials=[material], meshes=[{'primitives': [{'attributes': attributes, 'indices': index, 'material': 0}]}], scenes=[{'nodes': list(range(len(doc['nodes'])))}], scene=0)
    doc['buffers'] = [{'byteLength': len(data), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(data).decode()}]
    return json.dumps(doc, separators=(',', ':')) + '\n'


def glb(text):
    doc = json.loads(text)
    binary = base64.b64decode(doc['buffers'][0].pop('uri').split(',')[1])
    encoded = json.dumps(doc, separators=(',', ':')).encode()
    encoded += b' ' * (-len(encoded) % 4)
    binary += b'\0' * (-len(binary) % 4)
    return struct.pack('<3I', 0x46546C67, 2, 28 + len(encoded) + len(binary)) + struct.pack('<2I', len(encoded), 0x4E4F534A) + encoded + struct.pack('<2I', len(binary), 0x004E4942) + binary


if __name__ == '__main__':
    ROOT.mkdir(exist_ok=True)
    for kind in ['cut', 'skin', 'glass', 'mirror']:
        if kind == 'skin':
            (ROOT / 'skin.glb').write_bytes(glb(model(kind)))
        else:
            (ROOT / (kind + '.gltf')).write_text(model(kind), encoding='utf8', newline='\n')
    # A normal multi-file export, including safe parent-relative references within assets.
    external = json.loads(model('cut'))
    external['materials'][0]['alphaMode'] = 'OPAQUE'
    external['materials'][0]['pbrMetallicRoughness']['baseColorFactor'] = [.8,.55,.3,1]
    uri = external['buffers'][0]['uri']
    external['buffers'][0]['uri'] = '../buffers/mesh.bin'
    external['images'][0]['uri'] = '../images/check.png'
    for folder in ['models', 'buffers', 'images']:
        (ROOT / 'external' / folder).mkdir(parents=True, exist_ok=True)
    (ROOT / 'external/buffers/mesh.bin').write_bytes(base64.b64decode(uri.split(',')[1]))
    (ROOT / 'external/images/check.png').write_bytes(png())
    (ROOT / 'external/models/plain.gltf').write_text(json.dumps(external, separators=(',', ':')) + '\n', encoding='utf8', newline='\n')
