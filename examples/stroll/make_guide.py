"""Writes `examples/stroll/stroll.blood` into the doc of `engine/figure/package.blood` and into `docs/guide.md`.

usage: python3 examples/stroll/make_guide.py. Run it from the workspace root after you change the game.
"""
import re


def read(p):
    return open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")


game = read("examples/stroll/stroll.blood").rstrip("\n")
for path, shown in [
    ("engine/figure/package.blood", "".join(("/// " + line).rstrip() + "\n" for line in ("```blood\n" + game + "\n```").split("\n"))),
    ("docs/guide.md", "```blood\n" + game + "\n```\n"),
]:
    text = read(path)
    sign = "/// " if path.endswith(".blood") else ""
    from_ = text.index(sign + "```blood\n" + sign + "/// A character from a downloaded file walks")
    to = text.index("\n" + sign + "```\n", from_) + len("\n" + sign + "```\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text[:from_] + shown + text[to:])
    print("wrote", path)
