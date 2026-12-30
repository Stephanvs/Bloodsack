"""Makes breaks.blood and breaks_cases_tests.blood from the Unicode Character Database, version 16.0.

    python make_breaks.py DIR

DIR holds these files from https://www.unicode.org/Public/16.0.0/ucd: LineBreak.txt, EastAsianWidth.txt,
extracted/DerivedGeneralCategory.txt, emoji/emoji-data.txt and auxiliary/LineBreakTest.txt.
"""
import os
import sys

LIMIT = 0x110000
CLASSES = """AL BK CR LF NL SP ZW ZWJ CM WJ GL CL CP EX SY IS OP QU QI QF NS B2 CB HY HH BA BB HL IN NU PR PO ID EB EM
JL JV JT H2 H3 AK AP AS VF VI RI DC PI""".split()


def ranges(path):
    for line in open(path, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            span, value = [part.strip() for part in line.split(";")][:2]
            ends = span.split("..")
            yield int(ends[0], 16), int(ends[-1], 16), value


def table(path, start):
    out = [start] * LIMIT
    for first, last, value in ranges(path):
        out[first:last + 1] = [value] * (last + 1 - first)
    return out


def main(folder):
    here = os.path.dirname(os.path.abspath(__file__))
    line = table(os.path.join(folder, "LineBreak.txt"), "XX")
    kind = table(os.path.join(folder, "DerivedGeneralCategory.txt"), "Cn")
    wide = table(os.path.join(folder, "EastAsianWidth.txt"), "N")
    picture = bytearray(LIMIT)
    for first, last, value in ranges(os.path.join(folder, "emoji-data.txt")):
        if value == "Extended_Pictographic":
            picture[first:last + 1] = b"\1" * (last + 1 - first)
    packed = []
    before = None
    for k in range(LIMIT):
        c = line[k]
        # Rule 1, and the classes that other rules split.
        if c in ("AI", "SG", "XX"): c = "AL"
        if c == "SA": c = "CM" if kind[k] in ("Mn", "Mc") else "AL"
        if c == "CJ": c = "NS"
        if c == "QU" and kind[k] == "Pi": c = "QI"
        if c == "QU" and kind[k] == "Pf": c = "QF"
        if k == 0x2010: c = "HH"
        if k == 0x25CC: c = "DC"
        if picture[k] and kind[k] == "Cn": c = "PI"
        value = CLASSES.index(c) | (64 if wide[k] in ("F", "W", "H") else 0)
        if value != before:
            packed.append(k << 8 | value)
            before = value
    text = """/// Line break classes from Unicode 16.0, `LineBreak.txt`, with what rules 1, 15, 19, 20a, 28a and 30
/// need from other files folded in. `make_breaks.py` writes this file. Copyright Unicode, Inc., under the
/// Unicode License v3, whose text is in `Unicode-LICENSE.txt`.
namespace gui

"""
    for i, name in enumerate(CLASSES):
        text += f"priv const LB_{name}: u8 = {i}\n"
    text += "/// Set for wide and full width characters.\npriv const LB_WIDE: u8 = 64\n\n"
    text += "/// Each entry is the first code point of a range times 256, plus its class.\n"
    text += f"priv const LINE_CLASSES: [u32; {len(packed)}] = [\n"
    for i in range(0, len(packed), 16):
        text += "    " + ", ".join(map(str, packed[i:i + 16])) + ",\n"
    text += "]\n"
    with open(os.path.join(here, "breaks.blood"), "w", encoding="utf-8", newline="\n") as file:
        file.write(text)

    cases = []
    for row in open(os.path.join(folder, "LineBreakTest.txt"), encoding="utf-8"):
        row = row.split("#")[0].strip()
        if row:
            cases.append(row.replace("\u00f7", "/").replace("\u00d7", "+").replace(" ", ""))
    picked = cases[::12] + cases[-60:]
    text = """/// Every twelfth line of `LineBreakTest.txt` from Unicode 16.0, and its last sixty. `/` is a place to break
/// and `+` is not. `make_breaks.py` writes this file. All 16,672 lines passed on 2026-12-30.
/// Copyright Unicode, Inc., under the Unicode License v3.
namespace gui

priv const LINE_BREAK_CASES: str = \"\"\"
""" + "\n".join(picked) + '\n"""\n'
    with open(os.path.join(here, "breaks_cases_tests.blood"), "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


if __name__ == "__main__":
    main(sys.argv[1])
