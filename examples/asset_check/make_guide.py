"""Writes the guide in the doc of `engine/assets/package.blood`, with the programs of `guide.blood` in it.

usage: python examples/asset_check/make_guide.py. Run it from the workspace root after you change a program.
"""
import pathlib, re
source = pathlib.Path("examples/asset_check/guide.blood").read_text(encoding="utf-8")
programs = {m[1]: m[2] for m in re.finditer(r"// guide: (.*?)\n(.*?)// end\n", source, re.S)}
text = pathlib.Path("examples/asset_check/guide.md").read_text(encoding="utf-8")
for name, code in programs.items():
    assert "{{%s}}" % name in text, name
    text = text.replace("{{%s}}" % name, "```blood\n" + code.rstrip("\n") + "\n```")
doc = "".join(("/// " + line).rstrip() + "\n" for line in text.rstrip("\n").split("\n"))
path = pathlib.Path("engine/assets/package.blood")
old = path.read_text(encoding="utf-8")
path.write_text(doc + old[old.index("Package {"):], encoding="utf-8", newline="\n")
print(len(programs), "programs,", doc.count("\n"), "lines")
