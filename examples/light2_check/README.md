# Lamps in flat games

A cave in pixel art, 320 by 180 pixels shown four times as large. The hero holds a torch, and each mushroom has a small lamp.

![The cave](pictures/cave.png)

The same cave in a window that two players share. The torch stands outside of the right part and still shines into it.

![The cave for two](pictures/cave_for_two.png)

| Command | Does |
|---|---|
| `blood run light2_check.main -- cave FOLDER` | saves the cave by day, with its lamps, and six times as large |
| `blood run light2_check.main -- two FOLDER` | saves the cave for two |
| `blood run light2_check.main -- alike FOLDER` | saves the cave as `engine/shot` draws it, without a graphics card |
| `blood run light2_check.main -- posts FOLDER` | saves posts and walls around a lamp |
| `blood run light2_check.main -- thin FOLDER` | saves a lamp inside of a ball, and one that touches a thin wall |
| `blood run light2_check.main -- scroll FOLDER` | saves a torch on a wall in eight pictures of a camera that scrolls by quarters of a pixel. All eight have to look alike |
| `blood run light2_check.main -- costs` | prints the time of each pass |
| `blood run light2_check.main -- errors` | prints how far soft shadows are from exact ones |

[`cave.blood`](cave.blood) is the scene, and shows all that a game writes. [`judge.blood`](judge.blood) works out the exact shadows. What the package does and does not do is in the comment of [`engine/light2`](../../engine/light2/package.blood).
