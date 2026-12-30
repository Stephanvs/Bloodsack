"""Makes ../data/fonts.blood from the fonts named in README.md.

    pip install fonttools skia-pathops
    python make.py Inter.ttf NotoSansHebrew.ttf ../data/fonts.blood
"""
import base64
import io
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer


def span(a, b):
    return list(range(a, b + 1))


LATIN = span(0x20, 0x7E) + span(0xA0, 0x17F) + [0x192] + span(0x218, 0x21B) + span(0x1E80, 0x1E85) + [0x1E9E, 0x1EF2, 0x1EF3]
GREEK = span(0x384, 0x3CE)
CYRILLIC = span(0x400, 0x45F) + [0x490, 0x491, 0x492, 0x493, 0x49A, 0x49B, 0x4A2, 0x4A3, 0x4AE, 0x4AF, 0x4B0, 0x4B1, 0x4BA, 0x4BB, 0x4D8, 0x4D9, 0x4E8, 0x4E9]
SIGNS = span(0x2010, 0x2015) + span(0x2018, 0x201E) + [
    0x2009, 0x2020, 0x2021, 0x2022, 0x2026, 0x202F, 0x2030, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC, 0x20B4, 0x20BD, 0x2116, 0x2122,
    0x2212, 0x221E, 0x2248, 0x2260, 0x2264, 0x2265]
PICTURES = span(0x2190, 0x2193) + [
    0x21A9, 0x21B5, 0x21E7, 0x232B, 0x25B2, 0x25B6, 0x25BC, 0x25C0, 0x25CB, 0x25CF, 0x2605, 0x2606, 0x2665, 0x2713, 0x2715, 0x2717]
MARKS = span(0x300, 0x304) + span(0x306, 0x308) + [0x30A, 0x30B, 0x30C, 0x323, 0x326, 0x327, 0x328]
HEBREW = span(0x5B0, 0x5BC) + [0x5BE, 0x5BF, 0x5C1, 0x5C2] + span(0x5D0, 0x5EA) + [0x5F3, 0x5F4]


def cut(path, axes, characters, features):
    """One weight of a variable font, with these characters, without hints and without overlaps."""
    font = instancer.instantiateVariableFont(TTFont(path, recalcTimestamp=False), axes, overlap=instancer.OverlapMode.REMOVE)
    options = subset.Options()
    options.layout_features = features
    options.hinting = False
    options.glyph_names = False
    options.notdef_outline = True
    options.name_IDs = [0, 13, 14]
    options.name_languages = [0x409]
    options.drop_tables += ["STAT", "meta", "DSIG", "gasp"] + ([] if "mark" in features else ["GDEF"])
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=characters)
    cutter.subset(font)
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def main(inter, hebrew, out):
    everything = LATIN + GREEK + CYRILLIC + SIGNS + PICTURES + MARKS
    fonts = [
        ("text_font", "Inter Medium, for running text.", cut(inter, {"opsz": 16, "wght": 500}, everything, ["kern", "mark"])),
        ("title_font", "Inter Bold, for titles and buttons.", cut(inter, {"opsz": 28, "wght": 750}, LATIN + GREEK + CYRILLIC + SIGNS, ["kern"])),
        ("hebrew_font", "Noto Sans Hebrew Medium, for what the first two lack.", cut(hebrew, {"wdth": 100, "wght": 500}, HEBREW, ["kern", "mark"])),
    ]
    text = """/// The built-in fonts, as TrueType files cut down to the letters that `fonts/README.md` lists. All are
/// under the SIL Open Font License 1.1, whose text is in `fonts/`. `fonts/make.py` writes this file.
///
/// - Inter, copyright 2020 The Inter Project Authors.
/// - Noto Sans Hebrew, copyright 2022 The Noto Project Authors.
namespace gui

// The files are written as base64 text. A byte literal of this size would be compiled into code that
// builds it one byte at a time.
priv fn unpack(text: str) -> Vec<u8> { std.enc.base64_decode_vec(text, std.enc.Base64.Standard) ?? [] }
"""
    for name, about, data in fonts:
        text += f'\n/// {about}\npriv fn {name}() -> Vec<u8> {{ unpack({name.upper()}) }}\n'
        text += f'priv const {name.upper()}: str = "{base64.b64encode(data).decode()}"\n'
    with open(out, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


if __name__ == "__main__":
    main(*sys.argv[1:4])
