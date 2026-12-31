# Walls

Replace the sound step with one borrowed geometry query:

```blood
sound.step3_with_walls(mut w.sound, w.transform, mut cx, w.phys.space) {
    walls, path => walls.thickness(path.from, path.to)
}
```

Use `step2_with_walls` in 2D. Geometry is an explicit borrowed argument because capturing another field of a mutably borrowed world can alias that world in Blood. The mixer stores no callback and depends on no physics package. `hear2_with_walls` and `hear3_with_walls` do the same for a sound part outside a rollback world. A custom mixer calls `muffled_by` after following its sources and before mixing.

The callback gets the listener and source positions, source entity when known, and listener index. Return finite equivalent solid metres in `0..1000`, zero for clear. Ignore the source and listener bodies in the adapter. The 2D query uses the XY plane; `Ears.depth` stays with panning. `Mixer.problems()` names bad answers and retains the prior valid answer. Manual `Source.occlusion` still works. Ordinary step/hear calls turn automatic queries off, with a smooth return to clear.

New paths go first, before their first block is mixed, with at most sixteen callback calls in one mixer frame. New voices without all their initial listener answers wait silently without advancing the clip, then start with the answer's gain and cutoff already set. Twenty bursts with one listener are all answered by the next frame, without any clear onset. A saved round-robin cursor spends what remains of a four-call budget on older paths. Each pair is asked at most four times a second, using output sample counters. More listeners share these budgets and increase latency; the limit is 16 listeners. Later geometry changes use the existing gain/cutoff slides. The cursor, valid-answer flags, deadlines, same-frame budget and filter state survive snapshots and mixer moments. The same geometry and commands produce the same samples.

The visual caption tag describes a cue that was muffled when emitted. It follows the direction in the menu's language, while the translated source text and key stay intact. It is not a live meter of a looping source. No tag is emitted for a clear cue. Snapshot formats that contain mixers, audio or `SoundCaption` have changed and need a new recording.

The model is deliberately small. Equivalent thickness becomes obstruction `o = 1 - (1 - manual) * exp(-4 * metres)`, then gain `1 - 0.7 * o` and low-pass cutoff `20000 * exp(-3.5 * o)` Hz. The existing per-voice low-pass and its gain and logarithmic cutoff slides do the work. A clear answer adds no attenuation or filter; exceeding the onset cap can delay a new voice. Ordinary calls keep their existing samples. There is no diffraction, transmission spectrum by material, reflected sound or automatic room reverb.

[`Room3` and `Door2`](../../examples/muffle_check/rooms.blood) are silent demonstrations using actual physics walls and a door that opens. Both use `Space.thickness`, shared by `phys3` and `phys2`: a direct tree query of the solid intervals, including endpoints inside them. Overlapping colliders count once and air gaps count zero. The usual filter selects sound walls, ignores sensors by default and can exclude a body. Use a sound-wall layer to leave out the emitter's and listener's colliders. Triangle surfaces, height fields and chain edges have no solid volume and contribute zero; use solid wall colliders when their thickness matters. In 2D the callback is `walls.thickness(path.from.truncate(), path.to.truncate())`. There is no TileMap helper: its different grids and partial tile shapes need their own traversal, rather than a copied square-grid approximation.

```sh
blood test examples/muffle_check --engine native
blood run muffle_report.main -- spectrum.csv
python tools/muffle_report/plot.py spectrum.csv spectrum.png
blood build muffle_report.cost.main --release --opt 3 -o muffle-cost
```

The plotter requires Matplotlib. The report fits actual mixer output, never opens a device, and writes 148 magnitude measurements: 37 logarithmic frequencies from 60 to 18,000 Hz at four thicknesses. At 48 kHz it renders 16,384 stereo frames and fits the last 8,192 after smoothing and filter startup. Lines are the bilinear Butterworth formula including gain; circles are measurements. Their largest difference is `6.626e-6` dB, below the `0.1` dB limit.

![Measured wall response](../../examples/muffle_check/pictures/spectrum.png)

Measured source revision: `a231b86d255d41e969a3ebd2860eeacbad6d9d23a523f1edd862c86a0780b86e`, rebased onto `8e8c22581eecdfe90976ae1156777d7a8c7a39a1776b3b3b23a0d1e3a953993f`. Windows native release build with `--opt 3`, one mixing thread, inherited affinity restricted to four logical CPUs. Other work ran at the same time. Five rounds reverse the adjacent clear/blocked pairs in even rounds. Each case warms five batches and measures 15 batches calibrated towards 10 ms; the table gives the median of the five batch medians and their full range. One block is 64 stereo frames, or 1.333 ms of audio; a game frame is 800 stereo frames, or 16.667 ms. The callback benchmark updates all 64 moving sources each iteration, asks at most four paths, and mixes the full frame. Raw rounds are retained [with the tool](../../tools/muffle_report/results/windows.jsonl).

| Work for 64 voices | Median ms | Range ms |
|---|---:|---:|
| Clear block | 0.0131 | 0.0083..0.0152 |
| Explicitly queried clear block | 0.0122 | 0.0084..0.0147 |
| Wall-filtered block, speakers | 0.0233 | 0.0186..0.0275 |
| Wall-filtered block, headphones | 0.0560 | 0.0418..0.0665 |
| Moving clear sources, full frame | 0.1399 | 0.1175..0.1777 |
| Moving wall-filtered sources, constant query, full frame | 0.3302 | 0.2300..0.3746 |
| Moving wall-filtered sources, sixteen actual walls, full frame | 0.2694 | 0.2355..0.3397 |

All audio-only and constant-query cases allocate nothing in the timed loop. The shared physics thickness query makes 16 allocations, 7,264 bytes and four buffer copies per frame in this fixture, for its interval vectors. Results include concurrent-work noise and do not establish an isolated query cost: the queried-clear and real-geometry cases can even measure below a simpler comparison. These cases measure steady refresh after warming, not the maximum sixteen-onset burst. They are CPU mixing and geometry times, not an audio-device latency measurement.

An empty mixer has a 10,700-byte snapshot budget beyond the bare world and context. The saved schedule has a small schema header even before the first path is sampled. Sound assets and working audio blocks still stay outside snapshots.

The focused checks cover the filter formula, bit-identical clear output, monotonic thickness, steady and onset budgets, four-Hz cooldown, fair scheduling, invalid answers, listener selection, smoothing, slot reuse and saved continuation. A fifty-millisecond burst matches manual obstruction sample for sample from its first block; twenty simultaneous bursts stay within the cap and are all answered by the next frame, with bit-identical replay. The physics queries have known answers for inside endpoints, overlapping solids, air gaps, rotated boxes, round shapes and filters. Both physics demonstrations and the caption checks pass. Deliberate faults cover the scheduler, cutoff, replay and geometry boundaries. Full repository verification remains pending in CI.

After the rebase, the full selected sound package, demonstrations, caption checks and six new physics known answers pass all 191 tests. Thirteen deliberate faults are caught, including five new faults for onset overflow, playing an unanswered burst, sliding the first cutoff from clear, double-counting overlaps and losing inside endpoints.
