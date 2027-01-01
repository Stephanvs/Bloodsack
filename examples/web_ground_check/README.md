# Terrain in a browser game

The same game uses four materials, automatic height/slope placement and twelve small colour,
normal and height maps. B makes one hole and P paints one moss patch. Later presses leave those
edits alone. The maps are original periodic mathematical patterns, made only for this fixture.

From the repository root:

```sh
blood run web_ground_check.reference.main
blood run sack_tool.main -- build examples/web_ground_check --web --out .scratch/ground-web
node tools/web/ground-prove.mjs .scratch/ground-web .scratch/ground-native
```

The native reference is silent and offscreen. The isolated headless Edge proof compares six
480-by-270 frames at the standard tolerance: at most one pixel in a thousand over 6/255 in any
channel. It also checks the actual material pipeline, visible dig and paint changes, unchanged
world and clock after device destruction, and recreated terrain resources. The recovered picture
is compared with a fresh native renderer of the unchanged scene; accumulated temporal history
is discarded on both. All seven comparisons are byte-identical. No timing is claimed.

The ordinary main lends terrain through platform.play_with. The generated browser entry retains
ground.Show using ground.keep_ground/drop_ground and carries that same callback to frame draws
and recovery redraws. A game with no ground.Show does not retain or import ground.

Validation results are recorded in docs/design/ground-results.md after the proof runs.
