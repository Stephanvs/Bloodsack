# Motion matching

An opt-in selector for the existing animation player, proposed on 2027-01-01. It does not change the
player, the animator's saved bytes, the foot solver or a game that does not use it.

The implementation, pose strip, measured comparisons and verification record are in
[motion-matching/results.md](motion-matching/results.md).

## What an author writes

After loading the ordinary clips, including those from glTF, register the feet with `Rig.add_feet`
and bake `MotionSet.build(rig, clips)` once. The set is a shared asset. Give the character one new
component, `anim.Matcher.for_entity(entity)`, beside its ordinary `anim.Animator`. In the character's fixed update:

```blood
matcher.follow(set, rig, mut animator, anim.Trajectory.velocity(wanted, transform))
```

`wanted` is metres a second in the world; `transform` is the character's `sack.Transform3`. The helper
converts it, including character scale. `follow` predicts a curve from the current velocity and turn,
with a critically damped response of 0.3 seconds (an optional third argument). `Trajectory.way(route.points, place,
speed)` takes the points of an `engine/nav` route, measured in the world. An author may supply the
three future positions and facing directions directly. Run the existing animation, root travel,
`Animator.stand` and skinning afterwards, in their usual order. The selector neither teleports the
character to its request nor changes physics: the clips supply its travel. A physics game feeds the
actual character position back when it builds the next wanted path.

## What the set contains

This first version is for bipeds on the ground. At 30 samples a second, bake the positions and linear
velocities of the hips and both soles, two contact flags, and root positions and facing directions at
0.2, 0.5 and 1 second ahead. Positions and velocities are expressed in the current root's coordinates;
velocities include root travel. Loops continue across their seam; clips that play once stop at their
end. Feet and contacts come from the rig's existing foot descriptions and marks. Missing marks can be
made by `find_steps` before baking. Additive clips and blend spaces are refused as database sources.

Quantize the features at 1/1024, saturating at +/-32767. Path positions have weight 3 before
quantization, joint velocities 1/8, and positions, directions and contact flags 1. Squared integer distances, fixed weights, and
ties resolved by original clip/sample order make the choice independent of tree traversal order.
The query uses the current pose and its previous fixed step for body features, and replaces the
future path with the author's request. Search on the first step and then every six fixed steps;
between searches the selected clip continues. `Matcher.for_entity` spreads those searches over six
steps by entity index; starts, stops and turns over 45 degrees search immediately. Keep continuing when a new candidate offers no useful
improvement. A jump to another time uses `Player.play` with `again`, `from` and the existing inertial
fade. `Animator.stand` then retains the existing world-space foot locks.

## Search, storage and state

Build a balanced tree by splitting the widest feature dimension. Each node stores a bounding box;
leaves hold at most 16 samples. Visit the nearer child first and skip a box only when its lower bound
is strictly worse than the best score. This is an exact search, checked against an exhaustive oracle.
It normally examines a fraction of the frames, but exact search has an O(N * 32) worst case on
indistinguishable data. No claim of a constant worst-case time is made. Baking costs O(N log N)
sorting work plus clip sampling. A sample needs about 144 bytes and a binary tree about 35 more per
sample at full leaves: roughly 0.32 MiB for a minute, shared by every character. These are layout
estimates; the measurements will report sample counts, visits, bytes and timings separately.
Clips must last at least one fixed step, and a set is limited to one million samples.

The set has no mutable simulation state. The matcher saves its fixed-step search counter, lane, last
wish and diagnostic state through the normal component snapshot machinery. Its inspector fields name
the last candidate clip and second, pose/contact and path squared distances, sample visits, and whether
that candidate caused a transition. The existing animator
saves every pose, inertial offset, root drift and foot lock. Selection reads no clock, capacity,
thread or rendering state. Fixed updates select and advance; drawing only observes. Quantization
does not prove identical floating-point clip evaluation on untested platforms: cross-machine replay
needs the same baked clips and an actual comparison, which will be reported separately from local
save/restore and different display-rate tests.

## Evidence and limits

Use the same generated clips for a state-machine baseline and the matcher. The repository's existing
procedural gait is a starting point; direction, speed, starts and stops need a disclosed stand-in
set because the existing imported character is not a recorded locomotion collection. Fetch no clips.
Measure contact slide in millimetres, distance from the requested path, largest joint displacement
per fixed step, and repeated CPU time for 1 and 100 characters. Show start, sharp turn and stop in a
strip drawn from the actual evaluated poses. Each property gets a deliberately broken case. Search
correctness, pruning, saved continuation and independence from display cadence have focused tests.

This is not learned motion matching, retargeting, motion synthesis, automatic clip classification,
collision avoidance or a guarantee that a poor clip set can follow an arbitrary path. It does not
replace `anim.trail`, layers, the existing state machine or character physics. Unsupported input
must name the problem. Existing games must retain their pose fingerprints and replay bytes.

## Open descriptions used

- Simon Clavet, *Motion Matching and The Road to Next-Gen Animation*, GDC 2016:
  <https://www.gdcvault.com/play/1023280/Motion-Matching-and-The-Road>. Pose and future-trajectory
  matching; no vendor source is used.
- Daniel Holden, *Motion Matching* (2020):
  <https://theorangeduck.com/page/motion-matching>. Feature construction and bounded nearest-neighbour
  search.
- Daniel Holden, *Learned Motion Matching* (2020):
  <https://theorangeduck.com/page/learned-motion-matching>. Background and the distinction from this
  small, explicitly searched database.
- Daniel Holden, *Spring-It-On: The Game Developer's Spring-Roll-Call* (2021):
  <https://theorangeduck.com/page/spring-roll-call>. Discussion of inertialization. The engine already
  implements its own transition method, documented in `engine/anim/inertia.blood` and based on David
  Bollo's GDC 2018 talk; this work reuses it.
