"""Account for actual native allocations separately from timing.

Prepare with hardware_paths.py prepare FOLDER --trace, then run this script with FOLDER --out FILE.
It draws the same 1080p street in both modes and reads Vulkan's reported sizes and allocation ledger.
"""
import argparse
import json
from pathlib import Path
import time

from hardware_paths import invoke


def accounting(lines):
    memory, rays, special = {}, {}, {}
    peak_memory = peak_as = peak_bodies = peak_scene = peak_scratch = peak_instances = 0
    largest_build = largest_refit = bodies = instances = 0
    for line in lines:
        words = line.split()
        if not words:
            continue
        name, args = words[0], words[1:]
        if name == 'memory':
            key, size, _kind = map(int, args)
            if key in memory:
                raise ValueError('allocation was counted twice')
            memory[key] = size
            peak_memory = max(peak_memory, sum(memory.values()))
        elif name == 'freememory':
            key = int(args[0])
            if key not in memory:
                raise ValueError('free of an unrecorded allocation')
            del memory[key]
        elif name == 'rays':
            key, _buffer, _offset, size, kind = map(int, args)
            rays[key] = (size, kind)
            bodies += kind == 1
            peak_as = max(peak_as, sum(x[0] for x in rays.values()))
            peak_bodies = max(peak_bodies, sum(x[0] for x in rays.values() if x[1] == 1))
            peak_scene = max(peak_scene, sum(x[0] for x in rays.values() if x[1] == 0))
        elif name == 'raysizes':
            _size, build, refit = map(int, args[:3])
            largest_build, largest_refit = max(largest_build, build), max(largest_refit, refit)
        elif name == 'buffer':
            key, size, usage = map(int, args)
            # The backend has one growable device scratch buffer and transient host instance records.
            if usage in (0x20 | 0x20000, 0x80000 | 0x20000):
                special[key] = (size, usage)
                peak_scratch = max(peak_scratch, sum(x[0] for x in special.values() if x[1] == (0x20 | 0x20000)))
                peak_instances = max(peak_instances, sum(x[0] for x in special.values() if x[1] == (0x80000 | 0x20000)))
        elif name == 'destroy':
            key = int(args[0])
            rays.pop(key, None)
            special.pop(key, None)
        elif name == 'c' and len(args) > 2 and args[1] == 'raybuild' and int(args[2]) == 0:
            # Header before ':', then one instance count.
            instances = max(instances, int(args[args.index(':') + 1]))
    if memory or rays or special:
        raise ValueError('the process did not close every recorded allocation')
    return {'peak_vulkan_allocation_bytes': peak_memory, 'peak_acceleration_bytes': peak_as,
            'peak_body_bytes': peak_bodies, 'peak_scene_bytes': peak_scene,
            'peak_scratch_buffer_bytes': peak_scratch, 'peak_instance_buffer_bytes': peak_instances,
            'largest_build_scratch_requirement': largest_build, 'largest_refit_scratch_requirement': largest_refit,
            'bodies_created': bodies, 'most_instances': instances}


def measure(folder, out, scene):
    source = json.loads((folder / 'hardware-source.json').read_text())
    if source['dirty'] or not source.get('trace'):
        raise ValueError('memory accounting needs a clean prepared build with --trace')
    trace_folder = folder / 'ray-traces'
    results = {'source': source, 'scene': scene, 'width': 1920, 'height': 1080,
               'note': 'Separate traced runs; their times are not performance samples. Vulkan block peaks include host-visible allocations and allocator slack.', 'modes': {}}
    for mode in ('trees', 'card'):
        before = set(trace_folder.glob('*.trace'))
        run = invoke(folder, mode, scene, 1920, 1080, 1, time.monotonic() + 55)
        traces = set(trace_folder.glob('*.trace')) - before
        if len(traces) != 1:
            raise ValueError('expected one trace per run')
        data = accounting(next(iter(traces)).read_text().splitlines())
        data.update(shared_corner_capacity=run['shared_corner_bytes'], shared_fact_capacity=run['shared_fact_bytes'])
        results['modes'][mode] = data
    results['additional_peak_vulkan_bytes'] = results['modes']['card']['peak_vulkan_allocation_bytes'] - results['modes']['trees']['peak_vulkan_allocation_bytes']
    out.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--scene', default='street')
    args = parser.parse_args()
    measure(args.folder.resolve(), args.out.resolve(), args.scene)
