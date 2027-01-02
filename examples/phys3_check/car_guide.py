#!/usr/bin/env python3
"""Copy the complete tested car recipe into the guide. Usage: python examples/phys3_check/car_guide.py"""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'docs'))
from guide_pages import page_for

guide = page_for('<!-- car recipe -->', root)
source = (root / 'examples/phys3_check/guide_car.blood').read_text(encoding='utf-8')
begin, end = '<!-- car recipe -->', '<!-- end car recipe -->'
recipe = '''### Driving a car

Add a `phys3.Car` to `w.phys.car` on the same entity as a dynamic body, collider and transform. Set its controls in `fixed_update`, then call `phys3.step` once. The step finds the entity's body, drives the car and retains its changing wheel data from its very first step. No separate initialization step or body ID is needed.

Use `car.edit(entity) { mut car => ... }` for one car, or `sack.each` for several. Read its wheels with `car.get(entity)`; `wheel.pose(transform)` gives each wheel's complete drawing transform. Its optional second transform places a rim, tyre or another model part relative to the wheel. The chassis's scale, suspension, steering and rolling are included. A program that uses a bare `phys3.Space` instead of a Part can still pass `body: id` to `Car.four` and call `space.drive` itself.

This complete game uses only built-in models. It accelerates with W or the right trigger, reverses with S or the left trigger, steers with A/D or the left stick, and brakes with Space or the bottom gamepad button. Its actions can use the same rebinding UI as other games. The three tests check the first step, retained wheels, pushing a crate and continuing from a snapshot. In this repository `blood run guide.car.main` opens it. In a project from `sack new --3d`, add `phys3` and use this world in the project's `main`.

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
