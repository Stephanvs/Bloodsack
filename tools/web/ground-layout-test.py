"""Compare every generated ground entry's uniform minimum with the bytes its CPU packers bind.

Run with the repository's Blood compiler on PATH. The test discovers all generated
WGSL entries and computes their layouts, so adding an entry or a uniform cannot
silently inherit a handwritten size expectation.
"""
from pathlib import Path
import json
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]


def align(size, alignment):
    return (size + alignment - 1) // alignment * alignment


def arguments(text):
    depth, start, out = 0, 0, []
    for i, char in enumerate(text):
        if char in '<(':
            depth += 1
        elif char in '>)':
            depth -= 1
        elif char == ',' and depth == 0:
            out.append(text[start:i].strip())
            start = i + 1
    return out + [text[start:].strip()]


def layout_of(code):
    structs = dict(re.findall(r'struct\s+(\w+)\s*\{(.*?)\};', code, re.S))
    cache = {}

    def layout(name):
        name = name.strip()
        if name in cache:
            return cache[name]
        if name in ('f32', 'u32', 'i32'):
            return 4, 4
        vector = re.fullmatch(r'vec([234])<(.+)>', name)
        if vector:
            count = int(vector[1])
            scalar = layout(vector[2])[1]
            return (2 if count == 2 else 4) * scalar, count * scalar
        matrix = re.fullmatch(r'mat([234])x([234])<(.+)>', name)
        if matrix:
            alignment, size = layout(f'vec{matrix[2]}<{matrix[3]}>')
            return alignment, align(size, alignment) * int(matrix[1])
        if name.startswith('array<') and name.endswith('>'):
            element, count = arguments(name[6:-1])
            alignment, size = layout(element)
            count = re.fullmatch(r'(?:[iu]32\()?([0-9]+)\)?', count)
            if not count:
                raise AssertionError(f'unknown array length in {name}')
            return alignment, align(size, alignment) * int(count[1])
        if name not in structs:
            raise AssertionError(f'unknown generated layout type {name}')
        offset, largest = 0, 1
        for line in structs[name].splitlines():
            line = line.strip()
            if not line:
                continue
            member = re.fullmatch(r'((?:@\w+\([^)]+\)\s*)*)\w+\s*:\s*(.+),', line)
            if not member:
                raise AssertionError(f'unknown generated layout field {line}')
            alignment, size = layout(member[2])
            explicit = re.search(r'@align\((\d+)\)', member[1])
            if explicit:
                alignment = max(alignment, int(explicit[1]))
            explicit = re.search(r'@size\((\d+)\)', member[1])
            if explicit:
                size = max(size, int(explicit[1]))
            offset = align(offset, alignment) + size
            largest = max(largest, alignment)
        cache[name] = largest, align(offset, largest)
        return cache[name]

    return layout


def bound_for(name, typename, packets):
    if 'LayeredGround' in typename:
        return min(packets[k] for k in ('ordinary_layers', 'paged_layers'))
    if 'LayerSampling' in typename:
        return packets['sampling']
    if 'InlineGround' in typename:
        return packets['inline']
    if 'PageField' in typename:
        return packets['field']
    if 'Ground' in typename:
        return min(packets[k] for k in ('ordinary_plain', 'ordinary_layers', 'paged_plain', 'paged_layers'))
    if 'Frame' in typename:
        return packets['frame']
    if name.startswith('shadow_clip'):
        return packets['clip']
    if name.startswith('numeric'):
        return packets['numeric']
    raise AssertionError(f'new ground uniform {name}: {typename} needs an actual bound-packet sample')


class GroundLayoutTest(unittest.TestCase):
    def test_every_ground_entry_fits_its_bound_uniforms(self):
        run = subprocess.run(['blood', 'test', 'ground.ground uniform byte packets for generated layout validation', '--show-output'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        sample = re.search(r'GROUND_BOUND_BYTES (\[.*\])', run.stdout)
        self.assertIsNotNone(sample, run.stdout)
        packets = dict(zip(('ordinary_plain', 'ordinary_layers', 'paged_plain', 'paged_layers', 'inline', 'field', 'clip', 'numeric', 'frame', 'sampling'), json.loads(sample[1]), strict=True))
        self.assertTrue(all(size > 0 for size in packets.values()), packets)
        source = (ROOT / 'engine/wgpu/web_ground.blood').read_text(encoding='utf-8')
        entries = re.findall(r'^        "([^"]+)" => \(("(?:[^"\\]|\\.)*"), ("(?:[^"\\]|\\.)*")\)', source, re.M)
        self.assertTrue(entries, 'no generated ground entries')
        checked = 0
        for entry, quoted, why in entries:
            code = json.loads(quoted)
            self.assertTrue(code, f'{entry}: {json.loads(why)}')
            layout = layout_of(code)
            uniforms = re.findall(r'((?:@\w+\(\d+\)\s*)+)var<uniform>\s+(\w+)\s*:\s*([^;]+);', code)
            for decorations, name, typename in uniforms:
                minimum = layout(typename)[1]
                bound = bound_for(name, typename, packets)
                self.assertGreaterEqual(bound, minimum, f'{entry} {decorations.strip()} {name}: bound {bound}, generated minimum {minimum}')
                checked += 1
        print(f'ground layouts: {len(entries)} entries, {checked} uniform declarations fit actual CPU packets', flush=True)


if __name__ == '__main__':
    unittest.main()
