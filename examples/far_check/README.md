# Far sun shadow checks

Build once with `blood build far_check.main -o .scratch/far_check.exe`. The program runs offscreen and closes its own devices. Replace `dx` with `vk` for Vulkan.

```text
.scratch/far_check.exe walk dx 1200 0
.scratch/far_check.exe walk dx 1200 1200
.scratch/far_check.exe walk dx 1200 2400
.scratch/far_check.exe day dx 600 0
.scratch/far_check.exe pictures dx 2160
.scratch/far_check.exe pictures dx 2360
.scratch/far_check.exe wood-pictures dx
.scratch/far_check.exe costs dx dense-still 8
.scratch/far_check.exe costs dx dense 8
.scratch/far_check.exe costs dx dense 1
.scratch/far_check.exe costs dx near 8
.scratch/far_check.exe costs dx no-sun 8
.scratch/far_check.exe unchanged dx
```

The three walk calls cover a minute at 60 frames a second and 1.5 metres a second. Each compares every adjacent pair with a second renderer that redraws the far maps in full for every frame. The camera has a clear path through the field. The `day` call keeps the eye still and moves a low sun at the rate of a ten-minute day for ten seconds. Both save the worst cached-versus-fresh pair as a strip: cached above fresh, previous beside current, with absolute differences multiplied by 16 below.

`pictures` saves actual 1920 by 1080 cached, fresh and disabled-map pictures for the named frame and its successor. The suggested frames place rows of boxes near the 250 and 80 metre transitions. `wood-pictures` draws the dense wood with a sun about seven degrees above the horizon. These supplement the low-resolution temporal measurements.

`costs` has four rows: one or four views, each steady or cut. It warms for 96 frames, then alternates disabled and enabled maps for 16 samples. A GPU sample records the same prepared frame `repeats` times between waits. The default is eight, which reduces submission overhead but makes the maximum an average over eight frames. Use one for an observed single-frame peak. CPU samples record one frame before submission. The reported normal cost is the lower quartile; repeat whole runs and compare their medians. `dense` is a deterministic two-kilometre wood of 5,000 trunks and 5,000 ball crowns under a moving sun; `dense-still` holds the sun still. `near` and `no-sun` allocate no far maps. Requested texture bytes and world-buffer/staging bytes are reported separately; driver allocation overhead is not included.

`unchanged` checks every RGBA byte with the setting enabled and disabled, asserts zero far passes, saves the pictures and prints a pixel fingerprint for a separately compiled baseline.

`blood test examples/far_check` probes both sun filters at the grazing yard wall, full and half near-map sizes, shadows beyond both transitions, dynamic-light and fog bindings, and a distant hill under a low sun. `python examples/far_check/faults.py` deliberately breaks four cache rules and checks that the renderer tests notice each one, restoring the source after every run.

The measured results and limits are in [the research report](../../docs/design/research/far-shadows.md).
