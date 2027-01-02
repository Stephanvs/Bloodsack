"""Refresh the one complete motion-matching program in docs/guide.md."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "docs"))
from guide_pages import page_for

guide = page_for("<!-- motion-matching-program -->", root)
text = guide.read_text(encoding="utf-8")
begin = "<!-- motion-matching-program -->\n"
end = "<!-- /motion-matching-program -->"
program = (root / "examples/matching/matching.blood").read_text(encoding="utf-8").rstrip()
shown = begin + "<!-- file: examples/matching/matching.blood -->\n```blood\n" + program + "\n```\n" + end
if begin in text:
    start = text.index(begin)
    stop = text.index(end, start) + len(end)
    text = text[:start] + shown + text[stop:]
else:
    marker = "## 12. A level from a file"
    section = """### Choosing animation by where the character should go

`anim.Matcher` replaces the hand-written animation state machine. Bake a shared `anim.MotionSet`
after loading ordinary clips and registering the two feet. The one `m.follow` call below takes a
world-space stick velocity and the actual character transform. It predicts a curved path, chooses a
clip and second, and keeps the existing inertial transitions and foot locks. Pass the remaining
`nav.Route.points` to `anim.Trajectory.way` for a navigation path. The inspector shows the candidate,
pose and path errors, and whether it caused a transition.

This complete example draws the character's joints. `matching.collection()` supplies the disclosed
procedural stand-in clips in [examples/matching/clips.blood](../examples/matching/clips.blood); they
are not motion capture. For glTF, bake the same set from the rig and clip handles that the file loaded.
The [design and measurements](design/motion-matching.md) give the limits and the comparison.

"""
    text = text.replace(marker, section + shown + "\n\n" + marker, 1)
guide.write_text(text, encoding="utf-8", newline="\n")
print("wrote", guide.relative_to(root), "motion-matching program")
