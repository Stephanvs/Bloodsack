# The built-in fonts

`../data/fonts.blood` holds three fonts as text. Each is a cut-down version of an open font under the SIL Open Font License 1.1.

| Name in the code | Font | Weight | Covers | Licence |
|---|---|---|---|---|
| `text_font` | Inter, optical size 16 | 500 | Latin, Greek, Cyrillic, signs, marks | [Inter-OFL.txt](Inter-OFL.txt) |
| `title_font` | Inter, optical size 28 | 750 | Latin, Greek, Cyrillic | [Inter-OFL.txt](Inter-OFL.txt) |
| `hebrew_font` | Noto Sans Hebrew | 500 | Hebrew letters and points | [NotoSansHebrew-OFL.txt](NotoSansHebrew-OFL.txt) |

Neither font has a reserved name, so a changed version may keep its name.

## Sources

Both were downloaded on 2026-12-30 from the Google Fonts repository, `github.com/google/fonts`.

- `ofl/inter/Inter[opsz,wght].ttf`
- `ofl/notosanshebrew/NotoSansHebrew[wdth,wght].ttf`

## Making them again

`subset.py` cuts them down with fontTools 4.69 and skia-pathops. It picks one weight, merges parts of letters that lie over each other, and keeps kerning and the places of marks. It drops hints, because letters are drawn from distance fields. The three results are then written as base64 text into `../data/fonts.blood`.

A game does not need any of this. `ui.set_font(.Text, file)` replaces a built-in font by any `.ttf` or `.otf`, and `ui.add_font(file)` adds one for more characters.

## Small CJK test font

`../data/cjk_font_tests.blood` encodes Sack CJK Test, a renamed subset of the
official Noto Sans Mono CJK JP Regular 2.004 release. It has 69 scalars and 70
glyphs in 10,564 decoded bytes. Its complete copyright and SIL Open Font License
1.1 notice is beside it in [`CjkTest-OFL.txt`](../data/CjkTest-OFL.txt), and in
[`THIRD_PARTY.md`](../../../THIRD_PARTY.md). The `_tests.blood` file is excluded
from copied games. Games supply their own font assets.

[`cjk_subset.py`](cjk_subset.py) regenerates it with fontTools 4.69.1. Supply
`NotoSansMonoCJKjp-Regular.otf` from the official `11_NotoSansMonoCJKjp.zip` asset
of <https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004>. The script
checks the original file's SHA-256, keeps the test characters and the engine's
used layout features, drops hints, renames the font and fixes timestamps. It
refuses an output over 16 KiB. It downloads and installs nothing.

```
python engine/gui/fonts/cjk_subset.py NotoSansMonoCJKjp-Regular.otf
```

Expected decoded SHA-256:
`4c905b445238bbb0c48280fd30f1f59605c901754cd051da5ae95cbdb6e6fc71`.
The tests read actual CID CFF outlines and compare composed and decomposed
kana and modern Hangul, including complete menu quads and atlas pixels.
