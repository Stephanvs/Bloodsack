# paths_check

Checks `engine/paths` against rooms whose light can be worked out by hand and against the path tracer of `tools/reference`, on Direct3D 12 and on Vulkan, and measures it. `room.blood` is a whole small game with path tracing, and `photo.blood` has a photo mode.

## Commands

```sh
blood run --release paths_check.room.main                 # the game. Hold Space, and let go
blood run --release paths_check.photo.main                # P takes a photo, and the arrows move the camera
blood run --release paths_check.main -- first             # three small frames with the validation layer. Run this first after a change to a shader
blood run --release paths_check.main -- hand vulkan       # light that can be worked out by hand
blood run --release paths_check.main -- still cornell direct3d12 2560 1440 60    # what a game pays, on a pretended screen of 60 pictures a second
blood run --release paths_check.main -- ends              # how many paths scenes need, and that the card then rests
blood run --release paths_check.main -- waits street      # what keeps a new scene from being traced, frame by frame
blood run --release paths_check.main -- worth             # the paths until 10, 5, 2, 1 and 0.2 of 100 pixels have visible grain
blood run --release paths_check.main -- fade street OUT_FOLDER                   # the change to the traced picture and back, frame by frame
blood run --release paths_check.main -- compare street TRUTH_FOLDER OUT.png      # needs pictures of light_check's truth
```

## Results

RTX 3090, December 2026.

| | |
|---|---|
| White things before an even sky | 0.9999 to 1.0000 of the sky, for a roughness of 0.1, 0.5 and 1 |
| A round room that sends back 0.2, 0.5 and 0.8 | 1.058, 1.020 and 1.016 of the sum. The coat of the material is not in the sum |
| Two suns and some lamps in one picture | 1.0000 of the sum of three pictures with one kind each |
| Stretched and mirrored things | The mean light of each is within 0.004 of the same things as models of their own |
| A white screen in the open under the sky of `air.Outdoors`, at 12, 18.5 and 20 hours, its side toward the sun and the one away from it | 0.99 to 1.03 of the game's own light. With the renderer's small sky it would be 0.90 toward a low sun |
| Light over the reference's, after 1,024 paths | cornell 1.005, doorway 1.000, street 1.000, panel 1.004, mover 1.008, columns 0.966 |
| FLIP to the reference, after 1,024 paths | cornell 0.026, doorway 0.050, street 0.060, panel 0.028, mover 0.027, columns 0.057. Two runs of the reference are 0.016 to 0.082 apart |
| A frame of cornell at 2560 by 1440 | 6.9 ms without path tracing, 15.0 ms while it traces |
| A frame of street at 2560 by 1440 with `.Always` | 19 ms |
| Still frames until it begins to show, at 1280 by 720 and 60 pictures a second | cornell 127, columns 143 to 312, street 1,665 to 1,705, doorway 9,454. Other programs used the card as well, most of all during the last one |
| The change to the traced picture | At most 0.05 (cornell) to 0.14 (street) of the 255 steps of a screen from one frame to the next, as a mean of all pixels. The change back is at most 0.16 (cornell) to 0.46 (street). Walking changes 0.08 to 0.45 |

[`pictures/room.png`](pictures/room.png) shows the game's own light and the path traced picture of `room.blood`. [`pictures/change.png`](pictures/change.png) shows the change frame by frame: the first frame, 24 and 40 frames later, and then 4 and 20 frames after a key was pressed.

The scenes in `scenes.blood`, `studio.blood` and `adopt.blood` are copies from `examples/light_check`, which is a program and cannot be used by another one.
