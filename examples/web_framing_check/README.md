# Window camera comparison

Run `blood build web_framing_check.reference.main -o .scratch/cameras.exe`,
then `.scratch/cameras.exe` from the repository root on Windows. The program
uses SDL Direct3D12 offscreen with no window or sound device. It writes seven
780 by 1688 PNGs under `.scratch/phone-web/cameras`.

Three cameras compare full portrait widening (about 131 degrees vertically)
against the default 100-degree ceiling: the starter board, a camera behind a
character and first person. The board also shows `Eye3.fit` around the actual floor edges and
star appearance points. The bounded follow and first-person pictures keep objects
larger. The starter uses a shallower portrait pose and fits the actual points
with a five-percent margin; its board occupies about 82 percent of the width.

The executable asserts actual submitted view angles, and byte equality of the
old and live-window paths at 16:9 and wider, plus an explicit square camera.
These are native camera-policy pictures, not physical-phone execution.
