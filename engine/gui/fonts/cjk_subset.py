"""Make the test-only renamed CJK font from the official Noto Sans CJK 2.004 OTF.

Needs fontTools 4.69.1. Supply NotoSansMonoCJKjp-Regular.otf from the official
Sans2.004 release; this script downloads and installs nothing.
"""
import argparse
import base64
import hashlib
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

parser = argparse.ArgumentParser()
parser.add_argument('font', type=Path)
parser.add_argument('--check', action='store_true', help='compare the fixture without writing it')
args = parser.parse_args()
source = args.font.read_bytes()
if hashlib.sha256(source).hexdigest() != '4d01725be822d144cf9a56ade981e6fb920cd7a610b8fc24cc601a920beea5b9':
    parser.error('use the official NotoSansMonoCJKjp-Regular.otf from Sans2.004')
root = Path(__file__).resolve().parents[3]
text = '中文测试。下一行。「日本語」のテストです。한국어 문장을 표시합니다.한글한글がか\u3099こんにちは世界你好안녕하세요（）［］、！？ ぱは\u309aガカハパ하'
font = TTFont(args.font)
options = subset.Options()
options.hinting = False
options.layout_features = ['kern', 'mark', 'mkmk']
options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
cutter = subset.Subsetter(options)
cutter.populate(unicodes=set(map(ord, text)))
cutter.subset(font)
family = 'Sack CJK Test'
postscript = 'SackCJKTest-Regular'
font['name'].names = [n for n in font['name'].names if n.nameID not in {1, 3, 4, 6}]
for platform, encoding, language in [(3, 1, 0x409), (1, 0, 0)]:
    for number, value in [(1, family), (3, '1.000;SackCJKTest-Regular'), (4, family + ' Regular'), (6, postscript)]:
        font['name'].setName(value, number, platform, encoding, language)
if 'CFF ' in font:
    cff = font['CFF '].cff
    cff.fontNames = [postscript]
    for top in cff.topDictIndex:
        top.FamilyName = family
        top.FullName = family + ' Regular'
        if hasattr(top, 'FDArray'):
            for i, fd in enumerate(top.FDArray):
                fd.FontName = postscript + f'.FD{i}'
# Fix timestamps so repeated runs make the same fixture.
font.recalcTimestamp = False
font['head'].modified = font['head'].created
from io import BytesIO
output = BytesIO()
font.save(output)
blob = output.getvalue()
if len(blob) > 16384:
    parser.error('the test subset exceeds its 16 KiB limit; check fontTools version and the subset')
encoded = base64.b64encode(blob).decode('ascii')
target = root / 'engine/gui/data/cjk_font_tests.blood'
generated = '''/// Test-only subset of the official Noto Sans Mono CJK JP 2.004, renamed Sack CJK Test.
/// Copyright (c) 2014-2021 Adobe (http://www.adobe.com/), SIL Open Font License 1.1.
/// Full licence: CjkTest-OFL.txt beside this file. cjk_subset.py records the subset recipe.
namespace gui

fn cjk_test_font() -> Vec<u8> { unpack("%s") }
''' % encoded
if args.check:
    if target.read_text(encoding='utf-8') != generated:
        parser.error('the checked-in test font differs from the subset recipe')
else:
    target.write_text(generated, encoding='utf-8')
print(f'test font: {len(blob)} bytes, {len(font.getBestCmap())} scalars, {len(font.getGlyphOrder())} glyphs, sha256 {hashlib.sha256(blob).hexdigest()}')
