#!/usr/bin/env python3
"""Copy the complete tested car recipe into the guide. Usage: python examples/phys3_check/car_guide.py"""
from pathlib import Path

root = Path(__file__).resolve().parents[2]
guide = root / 'docs/guide.md'
source = (root / 'examples/phys3_check/guide_car.blood').read_text(encoding='utf-8')
begin, end = '<!-- car recipe -->', '<!-- end car recipe -->'
recipe = '''### Driving a car

A `phys3.Car` controls a body and keeps changing wheel data: suspension drop, road contact, slip and accumulated rotation. Keep the whole car in the world. The body components must first enter `Part.space`: after spawning them, `phys3.step_for(..., 0.0)` imports them without advancing time. `body_of` then returns the chassis's `BodyId`, so the car can exist before its first tick.

In each fixed step, own the car, set its controls, call `space.drive` and put it back, then call `phys3.step` once with the same time. `std.mem.take(mut w.car)` leaves `None` in the option and gives the game an owned value to change. A plain `if w.car is .Some(car)` borrows that payload; use it for reading, as in `draw`. Do not rebuild `Car.four` each tick: that discards its wheel state.

This complete game uses only built-in models. It accelerates with W or the right trigger, reverses with S or the left trigger, steers with A/D or the left stick, and brakes with Space or the bottom gamepad button. Its actions can use the same rebinding UI as other games. The tests check creation order, retained wheels, pushing a crate and continuing from a snapshot. In this repository `blood run guide.car.main` opens it. In a project from `sack new --3d`, add `phys3` and use this world in the project's `main`.

<!-- file: examples/phys3_check/guide_car.blood -->
```blood
''' + source + '```\n'
page = guide.read_text(encoding='utf-8')
block = begin + '\n' + recipe + end + '\n\n'
if begin in page:
    first = page.index(begin)
    last = page.index(end, first) + len(end)
    page = page[:first] + block.rstrip() + page[last:]
else:
    place = page.index('### Picking up a crate')
    page = page[:place] + block + page[place:]
guide.write_text(page, encoding='utf-8', newline='\n')
