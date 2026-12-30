# Bloodsack O+ mascot

[Watch the greeting](hello.mp4) · [Studio portrait](bloodsack.png) · [Transparent PNG](bloodsack-alpha.png)

Open [bloodsack.blend](bloodsack.blend) in Blender 5.3.1. Press **Space** to play the greeting or **F12** to render the current pose. The file opens at frame 32 with the rig in Pose Mode. Turn on **Show Overlays** in the viewport header to see the controls. Use Cycles to see the clear vinyl and its reflections.

## Animate

Select the rig and open **Dope Sheet → Action Editor**. Choose **Hop, wave & wink** or **Breathe**. Both actions loop over frames 1–72 at 24 fps. Frame 73 repeats the opening pose. Duplicate an action before editing it to keep the original.

| Control | How to pose it |
| --- | --- |
| `Root` | Move, turn or scale the whole mascot. |
| `Body` and `Head` | Shift the weight with `Body`, scale along its local Y axis for squash and stretch, then tilt `Head`. |
| `Boot.L/R` and `Knee.L/R` | Move the IK targets at the boots to take a step. Move the diamond in front of each knee to steer the bend. |
| `Arm.L/R`, `Elbow.L/R`, `Hand.L/R` | Rotate the FK controls from shoulder to mitten. |
| `Look` and `Brow.L/R` | Slide the eye control in front view. Lift or rotate each brow separately. |
| `Face` | Select the smiley and open **Bone Properties → Custom Properties**. Key `Blink.L` and `Blink.R` independently. `Smile` opens the mouth, `Ooh` rounds it and `Fangs` reveals the teeth. Each ranges from 0 to 1. |
| `Surface` | Rotate the line across the bag in front view. Tilt it against the body's lean to keep the surface level, then let it rock back a few frames later. The liquid motion is keyframed. |
| `Hook` and `Bubbles.L/R` | Rotate the hook in its eyelet and move the two groups of droplets independently. |

## Reuse in a shot

Use **File → Append → bloodsack.blend → Collection → Bloodsack** to bring the character and both actions into another scene. Leave **Instance Collections** off to pose it directly. The studio camera, lights and floor live in a separate collection. The materials are procedural and require no external textures or add-ons.

For a transparent image sequence, disable rendering for **Teal cyclorama**, enable **Render Properties → Film → Transparent** and keep **PNG → RGBA** in Output Properties. Set an output folder and render frames 1–72. The included MP4 has the teal background baked in.

The [original drawstring mascot](drawstring.blend) is a separate Blender project with its own rig and both animation loops.
