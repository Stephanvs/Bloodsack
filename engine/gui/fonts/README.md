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
