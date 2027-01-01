"""Summarize loading-UI functional evidence; these runs are not accepted timing samples."""
from pathlib import Path
import hashlib
import json
import re

from games import png

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-ui'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def case(name):
    path = DEST / f'proof-{name}.json'
    data = json.loads(path.read_text())
    proof = json.loads((DEST / f'proof-result-{name}.json').read_text())
    log = (DEST / f'proof-{name}.log').read_text()
    ordinary = [x for x in data['creations'] if not x['optional']]
    game = [x for x in data['pictures'] if not x['loading']]
    menus = [x for x in data['pictures'] if x['loading_ui']]
    misses = int(re.search(r'pipeline_misses=(\d+)', log)[1])
    assert menus and game and menus[0]['frame'] < game[0]['frame']
    assert misses == 0 and not data['missing'] and all(x['okay'] for x in data['creations'])
    assert not any(x['frame'] > game[0]['frame'] for x in ordinary)
    assert proof['stateBytesEqual'] and all(x['pixelsOver6'] == 0 for x in proof['pictures'])
    clock = data['first_since_window_ns']
    first_ui = title = None
    for i, frame in enumerate(data['pictures']):
        if i:
            clock += frame['gap_ns']
        if first_ui is None and frame['loading_ui']:
            first_ui = clock / 1e6
        if title is None and not frame['loading'] and frame['phase'] == 'Page.Title':
            title = clock / 1e6
    host = Path(str(path) + '.png.host.png')
    ui = Path(str(path) + '.png.loading-ui.png')
    pixels = png(ui)
    colors = len({tuple(pixels[2][i:i + 3]) for i in range(0, len(pixels[2]), 3)})
    assert sha(host) != sha(ui) and colors > 8
    return {
        'case': name, 'frames': len(data['pictures']), 'loadingFrames': sum(x['loading'] for x in data['pictures']),
        'uiLoadingFrames': len(menus), 'firstUiFrame': menus[0]['frame'], 'firstGameFrame': game[0]['frame'],
        'firstUiMsAfterWindow': first_ui, 'titleMsAfterWindow': title,
        'selectedCreations': len(ordinary), 'onDemandGaps': misses, 'creationsAfterFirstGame': 0,
        'shaderSubstitutions': len(data['replaced']), 'missingSubstitutions': data['missing'],
        'picturesCompared': len(proof['pictures']), 'picturesByteEqual': sum(x['bytesEqual'] for x in proof['pictures']),
        'largestChannelDifference': max(x['maxChannel'] for x in proof['pictures']), 'pixelsOver6': sum(x['pixelsOver6'] for x in proof['pictures']),
        'finalStateBytesEqual': proof['stateBytesEqual'], 'hostPictureSha256': sha(host), 'uiPictureSha256': sha(ui),
        'uiPictureDistinctColors': colors, 'rawReportSha256': sha(path),
        'pictures': [{'name': x['picture'], 'sha256': sha(DEST / x['picture'])} for x in proof['pictures']],
    }


def main():
    build = json.loads((DEST / 'build.json').read_text())
    assert sha(DEST / 'probe.exe') == build['executableSha256']
    rows = [case(name) for name in ['starter3', 'outdoor3']]
    manifest_path = ROOT / '.scratch/sdl-fresh/outdoor3-807/manifest.json'
    manifest = json.loads(manifest_path.read_text())
    assert (manifest_path.parent / 'submitted-to-driver.txt').exists()
    assert all(x['guardRetainedInDxilAssembly'] and x['baseSha256'] != x['freshSha256'] for x in manifest['rows'])
    preliminary = DEST / 'inventory-outdoor3.json'
    data = json.loads(preliminary.read_text())
    assert not data['missing'] and all(x['okay'] for x in data['creations'])
    misses = int(re.search(r'pipeline_misses=(\d+)', preliminary.with_suffix('.log').read_text())[1])
    assert misses == 0
    output = {
        'status': 'PASS', 'method': 'Functional hidden SDL/D3D12 capture and replay, default quality and jitter. One fresh outdoor shader set; no quiet interval, readbacks included. Times are observations, not accepted timing or an isolated comparison.',
        'build': build, 'freshSet': {'scenario': manifest['scenario'], 'nonce': manifest['nonce'], 'bodies': len(manifest['rows']), 'manifestSha256': sha(manifest_path)},
        'preliminaryOutdoor': {'frames': len(data['pictures']), 'playFrames': sum(x['phase'] == 'Page.Play' for x in data['pictures']), 'uiLoadingFrames': sum(x['loading_ui'] for x in data['pictures']), 'onDemandGaps': misses, 'rawReportSha256': sha(preliminary)},
        'cases': rows,
    }
    target = ROOT / 'docs/design/research/loading-ui.json'
    target.write_text(json.dumps(output, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
    for row in rows:
        print(f"PASS {row['case']}: gaps={row['onDemandGaps']}, own-UI loading={row['uiLoadingFrames']}, pictures={row['picturesByteEqual']}/{row['picturesCompared']} byte equal, state exact; title={row['titleMsAfterWindow']:.3f} ms after window (functional only)")


if __name__ == '__main__':
    main()
