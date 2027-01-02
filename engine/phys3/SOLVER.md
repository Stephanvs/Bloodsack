# Why the solver has this shape

`phys3` solves contacts with substeps and soft constraints, which Erin Catto calls Soft Step. It solves joints directly, a whole chain or ragdoll at once. This page says which methods were compared, what the experiments showed, and what follows from the choice.

## The three candidates

| | Soft Step (Catto) | XPBD for rigid bodies (Müller and others, 2020) | AVBD (Giles, Diaz, Yuksel, 2025) |
|---|---|---|---|
| Solves for | Velocities, with a spring and a damper in each constraint | Positions. Velocities follow from the change | Positions, one body at a time with a 6 by 6 system |
| Per step | 4 substeps with two passes each | 10 to 20 substeps with one pass each | A few passes over all bodies, no substeps |
| Friction | A cone on impulses that last from step to step | A cone on this substep's corrections | A cone on forces that last from step to step |
| Strong at | Stacks, joints and stable rest at a low cost | Joints, large angles, little code | Large mass ratios and stiff systems, many cores |
| Weak at | Stiffness has a ceiling, so stacks give way a little | Friction at rest, rounding far from the origin | Newest, least practice, most work for each body |

Soft Step was chosen for three reasons.

1. It keeps impulses from step to step, so a stack at rest starts each step with the answer.
2. Its softness is a formula. How far a contact gives way can be computed, and a test holds the code to that.
3. Its weak side is known and has a cure that costs only time, which is more substeps.

AVBD was built for joints and compared there, see below. For contacts it was compared on paper only.

## The experiment

`blood run --release phys3_check.lab.main -- 10` stands boxes of a metre on each other for 10 simulated seconds. Every solver gets its contacts from the same code. Sag is how much lower the top box is than stiff boxes would be. Drift is the furthest any box moves after second 5.

| Boxes | Solver | Sag, mm | Drift, mm | At the end |
|---|---|---|---|---|
| 5 | Soft Step, 4 substeps, 48 Hz | 2.7 | 0.005 | stands |
| 5 | Soft Step, 8 substeps, 96 Hz | 0.7 | 0.002 | stands |
| 5 | XPBD, 8 substeps | -10.9 | 65.0 | stands |
| 5 | XPBD, 20 substeps | -2.6 | 71.5 | stands |
| 10 | Soft Step, 4 substeps, 48 Hz | 10.8 | 0.7 | stands |
| 10 | Soft Step, 8 substeps, 96 Hz | 2.7 | 0.012 | stands |
| 10 | XPBD, 20 substeps | | | fell |
| 15 | Soft Step, 2 substeps, 24 Hz | | | fell |
| 15 | Soft Step, 4 substeps, 48 Hz | 24.2 | 2.3 | stands |
| 15 | Soft Step, 8 substeps, 96 Hz | 6.1 | 1.0 | stands |

**What this does not show.** The XPBD here is about 100 lines, written for this experiment from the paper. The paper's authors show stacks that stand, so a better version surely exists. Catto reports the same trouble in his comparison of eight 2D solvers: "I had trouble getting friction to work well with XPBD", and he adds that he may have made mistakes too ([Solver2D](https://box2d.org/posts/2024/02/solver2d/)). The result is a reason to choose what works here. It is not a verdict on XPBD.

## What the numbers mean

A contact gives way by `load / (mass * omega^2)`, where `omega` is its frequency in radians. Ten boxes on each other add up to `100 * g / omega^2`. That is 10.8 mm at 48 Hz, and the experiment measured 10.781 mm.

Stiffer is better up to a limit. When the frequency of a contact goes above a third of the substep rate, stacks of four and five boxes start to rock by themselves and never stop. `Config.contact_hertz` is therefore capped at 0.2071 of the substep rate, which is 49.7 Hz with 4 substeps. The table above was measured at 48 Hz.

A tower of twenty boxes is near the point where such springs let it buckle. With 4 substeps its top sways by up to 26 cm and does not come to rest within a minute. With 8 substeps it stands, overlaps by 1 mm, and is back in its place to a millimetre after a minute. The next section says what a space does about it by itself.

## Towers and heavy loads

A soft contact gives way by the force on it over the mass it holds and the square of its frequency. The lowest crate of a tower carries all the others with a spring made for one. So a tall tower sinks into itself and leans, and light crates under something heavy are pressed flat. A newcomer saw that, and had to find `substeps` to cure it.

**What does not help.** Stiffer springs for loaded contacts alone, with the same substeps: every tower rocks, and most fall. More substeps with stiffer springs for all: towers stand, and heaps rock for ever, because each small change of a contact now meets a stiff spring. With 8 substeps 13 of 36 bowls of mixed shapes came to rest, and with 4 it was 35.

**What does.** Each contact remembers how far its load would press it in. When that is 4.5 mm, the things around it take twice the substeps, and at 15 mm four times. They go back below 2.7 and 9 mm, so a load near a limit does not switch every step. Those are all that touch each other there, directly or through others. They get a block of their own, which shares no body with another one, and up to 1,024 of them can. When there are more, or when the space has joints, the whole space takes more. Only then can a spring be stiff without rocking, and only the contacts that carry much get such a spring, as stiff as their own load asks for. The load counts slowly. A contact moving faster than 0.05 m/s times its load divided by 4.5 mm, or 0.05 m/s if larger, keeps the help it already has instead of asking for more. A very heavy load can therefore ask while moving; a landing heap does not ask merely for its first large impulse.

Twenty-four starts for each tower, twenty seconds, with metre crates of 300 kg that stand up to a centimetre beside each other, and no setting. Sinking here is the deepest final contact overlap, not the top crate's total sag. These are matched starts measured on 2027-01-02; both rules keep all 120 towers standing.

| Tower | Old 3/10 mm: sinks at most, mm | New 4.5/15 mm: sinks at most, mm |
|---|---:|---:|
| 20 crates | 1.136 | 1.159 |
| 30 crates | 2.109 | 1.774 |
| 20 crates under the weight of 10 | 2.226 | 1.891 |
| 3 crates under the weight of 100 | 4.258 | 4.083 |
| 10 crates under the weight of 100 | 4.608 | 8.089 |

**What it costs.** The new limits reduce normal-point solve passes per step from 65,043 to 44,951 in the retained mixed heap of 1,000 bodies (30.9%) and from 147,955 to 133,092 at 2,000 (10.0%). Rain of 5,000 changes from 217,176 to 217,251, and the 20-crate tower from 1,274 to 1,268. These are exact work counts, not clock measurements. Raising the independent-body cap makes the threshold change worse in the larger heap, so the cap stays at 1,024.

The saving accepts up to 3.889 mm more sinking in a matched tower. All 36 mixed bowls still come to rest, and the five unslept towers have 0.461 mm of sway in the final ten seconds of a minute, versus 0.379 mm before. At 6/20 mm, four of the heavy ten-crate towers fall. The focused seed-2 regression guards that limit. The [complete matrix, raw observations and reproduction commands](../../docs/design/research/phys3-finer-steps.md) retain the rejected rules too. Recordings still load, but simulations with loaded contacts can now develop differently.

## Joints

Eleven links hang in a row with a ball of a hundred links' weight at the end. They are let go from level and swing for ten seconds. `blood run --release phys3_check.lab.main -- chain` prints the table, except for the first four rows, which are the solver this package had before.

| Solver | Widest gap, mm | Microseconds a step |
|---|---|---|
| Joint by joint, 4 substeps | 49.4 | 70 |
| Joint by joint, 8 substeps | 16.4 | 107 |
| Joint by joint, 16 substeps | 12.3 | 138 |
| Joint by joint, 32 substeps | 12.1 | 244 |
| AVBD, 10 rounds, 1 substep | 64 to 67 | 36 to 42 |
| AVBD, 40 rounds, 1 substep | 1.8 to 4.4 | 166 to 177 |
| AVBD, 10 rounds, 4 substeps | 4.5 to 13.0 | 157 to 180 |
| AVBD, 40 rounds, 4 substeps | 1.0 to 3.4 | 622 to 631 |
| Direct, 2 substeps | 0.062 | 137 |
| **Direct, 4 substeps (the default)** | **0.002** | **268** |

The ranges are for two speeds at which AVBD lets a joint's stiffness grow. Other programs used the processor at the same time, so the times are good to about a factor of two. The gaps do not depend on that.

- **More substeps** help up to about 12 mm and no further. The ball's weight has to travel through twelve joints, and each pass moves it by one.
- **AVBD** is steady and closes the gap with enough rounds. It gained no energy at all.
- **The direct solve** treats bodies that hang together without a loop as one tree. One sweep from the leaves to the root and one back solve all of their equations exactly (Baraff, 1996). It costs the most for each round and needs only one. It gained 29 J of 21,778 J.

Three things came with it.

- **Closing gaps.** A body that turns takes its joints round on an arc, and the solver moves them along a line. The same tree solve then moves the bodies until the gaps are closed, without touching their speeds.
- **Energy and turning momentum.** That move would slow a pendulum by 13 percent in ten seconds. A tree that hangs on the world and touches nothing gets back the energy that it lost there, and a tree that hangs on nothing gets back its turning momentum. A pendulum now loses 0.49 percent of a swing in ten seconds.
- **Contacts and joints in turns.** A contact stops one limb, and the joints then pull on it. The two go on in turns, at most eight times in a substep. The joints have the last word, because a gap would otherwise be closed by pushing a limb into the ground.
- **Factors that are kept.** The expensive part of the tree solve depends on where the bodies are and on which limits push, and not on their speeds. In the turns above no body moves, so a limb is factored again only when one of its limits starts or stops to push. The answers are the same to the last bit. For three ragdolls and 100 other bodies that fall into a bowl, the solver takes 2.0 s instead of 2.5 s for 780 steps in a release build.

**In a crowd only the first few people are solved like that.** A knock goes through many of them, so joints and contacts took all eight turns in each substep, and each turn went over everybody. Some limb always lay under somebody, too, and the whole space took four times the substeps for it. Now `Config.exact_joints` joints are solved exactly, which is four people. The others get the springs that solve loops, contacts and joints take at most one turn, and what presses on a limb asks for no more substeps. Chains, cranes, motors, slides and glue are always exact. Everybody still stops at a wall and falls asleep as one.

People who fall on each other in a column, one thread of a Ryzen 9 5950X that did other work too, December 2026. The last column is `phys` of Bones 0.11, another engine in Blood, with a person of the same eleven parts. The widest gap is that of any joint in the first five seconds.

| | Before | Now | Bones |
|---|---|---|---|
| 1 person: median step, widest gap | 0.17 ms, 0.3 mm | the same | under 0.01 ms, 56 mm |
| 10 people | 4.1 ms, 6 mm | 1.3 ms, 61 mm | 0.13 ms, 149 mm |
| 60 people | 107 ms, 16 mm | 4.1 ms, 176 mm | 1.0 ms, 340 mm |

A joint that closes a loop is solved on its own, with a spring, before the trees. In a bridge of ten planks between two banks that is the last one. With planks of 2 kg it opens by 7 mm on the empty bridge, and by 5 to 9 cm with somebody of 80 kg on it. The others stay closed to a tenth of a millimetre. A light limb under a heavy rock is still the weak spot: the contact is as soft as the limb is light, and a rock of 300 kg sinks into an arm by one or two centimetres.

### Rods, ropes and explicit springs

`Joint.distance(anchor_a, anchor_b, length)` has one row along the line between its anchors, so it
belongs to the same direct tree solve as the old joints. At length zero it has three rows, as a pin:
one radial direction cannot hold a point that has no distance yet. `.limited(0.0, length)` makes a
rope, with a row that only pulls when its longest length would be passed. A slack rope has no active
row, but its body's mass still has to be factored. That state has its own cache key.

`.sprung(hertz, damping)` uses the same fields and spring formula as `phys2`. On a distance joint it
pulls towards `length`, and on a hinge or slider towards position zero in its free direction. The
other rows of a hinge or slider stay exact. Spring forces act in both passes; relaxation must not
remove the force that is wanted there. A spring's impulse is saved, scales with a change of step
length, and is forgotten when a new mass or centre makes it wrong. Its coefficients use `f64`
intermediates so that large finite frequencies and damping do not overflow. Such trees stay out of
the crowd lane solver, while ordinary crowds keep their lanes.

Known-answer tests use a 2 m pendulum at a small angle (period `2 * pi * sqrt(2 / 9.81)`, within
1.5 percent), a 2 m rope that goes slack and never exceeds 2.001 m, and springs at 2 Hz. Their period
is within two percent of the damped formula in distance, slider and hinge joints. Distance and slider
springs of 0.5 and 7 kg sag by `9.81 / (2 * pi * 2)^2`, 62.12 mm, to within 1 mm, and carry their
weight to within three percent. Offset anchors keep length to 0.1 mm while a free pair keeps its
linear momentum. Other tests cover sleep and wake, retuning, mass changes, extreme finite settings,
and the same saved bytes after mixed step lengths on one or many threads.

`Joint.grab` pulls a point of the second body to a world target with a 4 Hz, critically damped
spring by default. It stays outside the direct tree solver: a hard row would ignore its force cap.
Its point impulse is capped to `strength * h` in each substep, and optional `facing` has a separately
capped turning impulse with the same bound in newton metres. The first body receives no force.
Retuning a target wakes the body; removing `facing` leaves it free to turn. A one-kilogram test crate
hangs the expected `g / (2 * pi * 4)^2` below its target within 2 mm. Other tests pin the crate while
pulling far away, check both caps, then release it, and compare saves on different thread counts.

`.aimed(at, hertz, damping, strength)` uses a spring impulse capped to `strength * h` on the free
direction of a hinge or slider. Their hard rows still belong to the exact tree. Limits clamp the
target first; an unlimited 3D hinge turns by the shorter route, while a limited hinge stays inside
its angle interval. In 2D the hinge position counts whole turns as before. Trees with explicit
springs or position motors do not get kinetic energy restored after their directions change:
their spring energy is intentional, and restoring lost kinetic energy there would add energy.
Tests cover 2 Hz periods within two percent, vertical sag within 1 mm, caps, retargeting, limits,
sleep, switches between position and speed motors, and mixed body times on different threads.

`.breaks(force)` records the largest point force seen while solving a substep, including a spring,
position motor or grab. A hit in the first substep still counts when the last one is calm. Only
joints with a breaking threshold enter the extra list. At the end of the step they are removed in
id order, so no current tree row becomes stale while it is in use. The threshold is a force, not a
torque. `Space.take_broken()` returns joint and body ids once; `Part.bumps.broken` names the `Tie`
entity. The module remembers a broken tie through saves instead of remaking it on the next step.
Changing its component, or leaving it absent for a step before readding it, rearms it. Tests check loads just above and below
one body's weight, early impulse peaks, wake and sleep, saved events, id order and thread replay.

## What else keeps things still

Three defects were found by asking why a pile would not fall asleep. Each looked like a weak solver, and none was one.

- **Points that change their identity.** Two turned boxes meet in up to eight points, and a manifold holds four. A fresh choice in every step flips between equals and loses the stored impulses. A manifold now keeps its four points while they still exist and still cover the area.
- **Three names for one contact.** On rolling ground the triangle's face, the box's face and a pair of edges are nearly equally good. When the box leans less than 25 degrees from the triangle, the contact is now always the triangle's face.
- **Impulses at two places.** The solver holds contact arms still during a step while the bodies move on. Each impulse between two moving bodies now gets the arm it really has, which keeps the pair's angular momentum to about 0.01 percent in hard collisions. A pair with a plank, a pole or a spear is left out, because they can begin to whirl within a step. Two rods of 90 cm that meet at 3 m/s lose 1.9 percent of it in the median and 8 at worst, and at 12 m/s 5.6 and 29. A rod and a box lose half a percent at 12 m/s.

A fourth cause lies in no single part. Pushing out an overlap lifts a box a little, and on a bump that feeds a rocking of a few millimetres at 6 to 9 cm a second, forever. A body therefore also counts as still when it stays within 8 mm of one place and moves slower than three times `Config.sleep_below`.

## Bounces

The solver stops things, and that costs energy. If a bounce only comes afterwards, it cannot know what was lost where three things met at once. So what arrives fast enough to bounce is struck before the solver runs, in every substep, one contact after the other, twice. A push then goes through a row of balls as in the toy.

- **How strong.** At each point a hit takes its push times half the sum of the speeds before and after out of the pair. When that sum over all points is nothing, a bounce of 1 keeps the energy to the last bit. That is one equation for a contact, whatever the order of its corners.
- **Two balls** push each other along the line between their centres, where they are in that substep. Held to the line from the beginning of the step they would push where they no longer touch, begin to turn without friction, and win or lose energy.
- **Who is struck** is decided once in a substep, by the true speeds. While the solver parts things that overlap they are faster for a moment. A ball in a heap then seemed to arrive, and stayed 19 cm inside its neighbour.

Forty things with a bounce of 1 in a closed room, without friction or gravity, ten seconds. The mean change of their energy:

| | Before | With the bounce after the solver, repaired | Now |
|---|---|---|---|
| Balls of 15 to 35 cm radius, 2 to 7 m/s | +251 % | -50 % | 0.0 % |
| The same, 8 to 14 m/s | +618 % | -74 % | 0.0 % |
| Boxes of 20 to 45 cm, 2 to 7 m/s | +466 % | +160 % | +24 % |
| The same, 8 to 14 m/s | +9 % | not measured | -55 % |
| Boxes of 40 to 90 cm, 2 to 7 m/s, up or down in the median | 115 % | not measured | 2.9 % |

The smaller boxes share so much of the energy as spin that they reach the limit of 94 radians a second, a quarter turn in a step. Two things happen there. A box that turns that far in a step has another inertia at its end than the solver counted with, and that adds energy. And the limit itself takes energy away. At 2 to 7 m/s the first is stronger, at 8 to 14 m/s the second. Before, the energy that came from nothing hid what the limit took. A higher limit is no way out: with one of 360 the fast boxes end with sixteen times their energy. A limit on the energy after each step cured the gain, and cost boxes of a normal size 6 to 10 %, so it is not in.

Contacts that neither bounce nor lie between two balls go through a loop of their own, which does not know of all this.

## Characters

**A character on something loose is like a box of its mass, except that it does not tip over.** Everywhere else its stand-in is a wall, as it always was. Three other ways were tried before. All of the weight as one blow a step threw a light crate away at 22 m/s a step. A mass that falls and presses at one point, up and down only, had no momentum along the ground: a sled with somebody on it stopped in half the way, a small ball carried them off at 29 m/s, and a lift went through them at a ceiling.

- **To the solver it is a body.** While a `Mover` stands on something dynamic, its stand-in is a dynamic body with its mass, which does not turn. It touches everything at its outline: both crates at an edge, the floor beside a button, the ceiling. So the weight is shared by itself, and what falls away under it falls freely.
- **Its feet hold and its sides do not.** The friction under the feet is that of the steepest slope that it can stand on. At its sides there is none, or it would hang on walls.
- **Its speed is that of what carries it.** It is kept from step to step, and that is its momentum. Its own steps are not in it. The walk adds them afterwards. When it lands, the speed of the fall is in it, so a landing is a blow. In that one step it counts for no more than what it lands on, as if it bent its knees. As a stiff box it makes a crate of 6 kg hop by 10 cm.
- **It counts for at most a hundred times the mass under its feet.** A cube of 0.1 kg is pressed 10 cm flat otherwise, and 1.3 cm with that. With a mass of 0 it presses on nothing, and is still carried.
- **In the air and on solid ground it is a wall, but not for what rises to its feet.** Otherwise somebody of 80 kg who hops on a ship of 20 tons that rises stops it dead, and so does somebody on a quay with a foot over the edge. The walk steps on it.
- **Only the walk moves it, and what it touches.** `kick`, `add_force` and `set_velocity` do nothing to a stand-in, on loose ground as on the floor. If they did, a blast would throw somebody off a crate and leave the one beside it standing. Two characters stop each other and do not push. A push would go through the feet of the other one into the sled that carries both, and drive it on for ever.
- **Whoever the game puts on other ground starts there afresh.** The speed of the old ground stays behind.

| 80 kg | Before | Now | A box |
|---|---|---|---|
| Sled of 80 kg that starts with 6 m/s, way | 9.2 m | 18.3 m | 18.3 m |
| Stand on a ball of 10 cm radius for 5 s | carried 12.7 m | 1.2 m | |
| Lift of 50,000 N under a ceiling | goes through them | stops | stops |
| Stand on the edge between two crates | changes ground 88 times in 5 s | never | |

A pile sleeps under a character who stands still, and wakes when the character leaves. Somebody who walks on something loose keeps it awake, with everything on it, as a box would that is pushed over it. Otherwise 80 kg could walk out to the end of a sleeping plank, and it would stay level in the air. It costs what those bodies cost: on a loose deck with 400 crates about 1.5 ms a step. A deck that shall sleep while people walk on it is fixed or kinematic.

## Cars

**A car on something loose presses with its weight and no more.** A wheel is a spring with a damper and a tyre. On a road all three are worked out once, before the step, because a road does not give way. What is loose does. A damper of 3,400 newtons for a metre a second, held still for a step, changes the speed of a cube of 6 kg by nine times what it should take away. So the cube was thrown off, and the next step threw it harder.

- **On loose ground the solver has the wheels.** It works them out in each substep, together with the contacts and the joints (`treads.blood`). The spring counts as it will be at the end of the substep, so it stays calm however light the thing below is. The car and the thing get the same push, and what the wheel pushed with is remembered for the next step.
- **On a road nothing changed,** not by a bit. A road is what is fixed or kinematic.
- **The motor pushes until the wheel rolls as fast as it may.** A wheel speeds up at most five times as fast as it would speed up the car. So a loose board is thrown out from under it, and not shot away.
- **A car sleeps together with what it stands on.** A wheel does not touch the road as a body does. So a car that sleeps looks in each step whether its road is still there and still at rest. And what changes a road wakes all that sleeps up to 1.5 m above it: when it is put elsewhere, loses a shape or comes loose.
- **A wheel that is new on something light gets finer substeps,** until most of its push is there. In one pass it gains no more than something light can take up. On a row of loose boards of 5 kg each wheel is on a new one in every second step, and the car sank to its belly.
- **The damper does not count rolling.** Where a wheel meets an edge, the ground faces it aslant, and part of the speed of the car goes into that slope. A damper that counts this throws the car up: at 30 m/s and a loose slab 8 cm thick by 35 cm, where the same step in a road does 13 cm. So it does not count. The next step finds the wheel higher up, and that lifts the car, as on a road.

| Car of 1,200 kg | Before | Now |
|---|---|---|
| Stands on four cubes of 6 kg: a cube ends | 554 m away | 1 cm away |
| Drives up two loose planks of 5 kg | they fly off with 500 m/s | they hold, and slip once at 2.4 m/s |
| Drives over a bridge with planks of 5 kg: fastest plank, widest gap | 104 m/s, 1.3 m | 12 m/s, 9 cm |
| Brakes on a loose plate of 10 kg on a slope of 14 degrees, way in 5 s | 2.61 m | stays |
| Sleeps on a floor that is taken away | hangs in the air | falls |

## What has to hold whatever happens

A space remembers much from step to step: impulses, contacts, who sleeps. All of that only saves work. So a step has to end almost the same in a space that has forgotten everything. `laws_tests.blood` holds the code to that and to seven more laws, in chance scenes where things are thrown, frozen, taken apart and made heavier. Each of these faults broke one of them:

| Fault | What a player saw |
|---|---|
| For the solver a sleeping body was a wall, until something touched it | A ball of 1,500 kg bounced off a sleeping crate of 24 kg, and the crate left with nine times the speed of the ball |
| Impulses stayed when a body got another mass | Two tons that became two kilograms jumped up at 8.6 m/s |
| A new shape moved the velocity of a body that was still being built | A fan of two blades fell 2 m in a second |
| Contacts kept the old centre of mass after `attach` | A crate with a heavy block at its side did not tip over |
| A frozen body kept its number in a neighbouring block | Crates sank into frozen ones, and strangers were pushed. Only with more than 320 awake bodies |
| When the cut of two faces left nothing, the shapes counted as 3 cm apart | Two boxes sank into each other for some steps, corner to corner. Of rocks that overlapped by a few millimetres, one pair in 120 had no contact |
| Some rocks were not closed | One hull in 20,000 had a corner a metre outside one of its faces |
| A contact was a plane also for what only flew past | A ball at 10 m/s, 5 mm beside an edge, stopped in mid air |
| A body did not know what slept on it | `Space.pushes` of a plate was empty, and that of the crate on it was not |
| Where joints are solved, a kinematic body stayed where the step began | What hung on a lift that rose at 4 m/s hung 7 cm below its hook |
| Joints kept the old centre of mass after `attach` | A door with a new handle jumped off its hinge |

- **A blow wakes in time.** What will be hit within a step wakes before the solver starts. It then meets its neighbours in the same step, and the blow goes on, also through joints. What is hit moves on together with what hit it, with the momentum that the two had and in the same direction. So the speed falls with the mass that moves, and each gap takes its time. In a row of crates a centimetre apart, one that comes with 3 m/s wakes the first three, and one with 12 m/s the first six. A bullet, a pebble and a football that hit a stack of four in a level of 256 crates wake 4, 4 and 8 of them. A blow is followed through at most eight bodies that were awake already. Something beyond the margin of 2 cm is not seen in that step, whether it sleeps or not.
- **The exact distance has the last word.** When the cut of two faces leaves nothing, the distance by Gilbert, Johnson and Keerthi decides. Two shapes without a contact are further apart than the margin.
- **What is slender needs more care.** A rod of 1.8 m that is 6 cm thick turns 450 times as easily around its length as across it. A small angle between the pose that the solver works with and the one that the spin is read in then becomes a huge spin, and that is energy from nothing. Such a body is turned halfway through the step by tumbling, the solver gets its tensor and its arms there, and it tumbles on from there. And in a pair with a slender one each body keeps the arm that it has when the step begins, because a hit can make it whirl within the step. That costs the pair a little angular momentum.

  | | Before | Now |
  |---|---|---|
  | Heaps of 120 rods that throw one faster than 20 m/s, where a fall gives 14 | 26 of 48, up to 500 m/s | 1 of 48, 38 m/s |
  | A round rod at 28 m/s crosses one that rests: it leaves faster than it came | 25 of 1,500 | 0 |
  | The same, more than twice as fast | 4 of 1,500 | 0 |
  | A spear at 14 m/s hits a fixed plate with its point: more than twice as fast | 2 of 1,500 | 7 of 1,500 |

  So a little energy still comes from nothing. The spear has reached the limit of spin, and gains in free flight there.
- **Each body is pushed on its own surface.** A contact stores one point, halfway between the two surfaces. When it is seen 20 cm ahead, that point is 10 cm outside of a rod that is 6 cm thick, and friction with such an arm spins the rod ever faster. So the solver gives each body the place on its own surface, and counts the way between the two as slip.
- **A patch keeps its four corners.** Two planks that cross at a small angle touch in a narrow rhombus. When only three of its corners counted, the middle of a plank was right on the edge between two of them, and a pile of six such planks fell over. Now its top moves 3 mm in eight seconds. A pile of twelve stands at 2 of 10 angles with the usual four substeps. With `Config.substeps` at 8 it stands at all of them, and before it stood at 4.
- **Thin things look their whole way ahead.** A plate of 5 cm that falls with 14 m/s goes 23 cm in a step. It used to jump right into another one, and the two then pushed each other along. A spear of 5 cm still gets up to twice as fast as a fall makes it. A small ball or a bullet does not look that far, because it would see what stands behind the thing that it hits. What the game speeds up between two steps, by a kick, a force or `set_velocity`, looks along its new way at once.
- **Known: a plate that spins fast can gain by a hit.** In free flight at 14 m/s, with both spinning at 30 radians a second, the energy grows by more than 2 percent in 11 of 600 hits of two plates, by 10 percent at worst, and in 22 of 600 of a plate and a box, by 42 percent at worst. Before, it was none, because plates jumped into each other instead. At 10 radians a second there is none.
- **Known: a long wall that may not sleep rocks.** Two walls of 60 bricks a layer, six layers high, with half a brick hanging over at the ends, move at up to 30 centimetres a second after 20 seconds with four substeps, before and now. When they may sleep, they come to rest. With three layers they lie still.
- **Known: a row of thin plates can change places.** Six plates 4 to 8 cm thick stand 4 to 22 mm apart, and a ball that is 33 to 67 times as heavy hits the first. In 84 of 240 rows some end behind each other when they are awake, and in 81 when they sleep. It was 56 and 47 before. With 16 substeps it is 42 and 42. So four substeps are too few for such a chain.
- **What flies past something goes on.** A contact is a plane through the nearest point, and what passes an edge within 2 to 3 cm crosses that plane without ever touching the thing. So before two that do not touch yet get a contact, the step follows their straight way, with gravity in it, and looks whether they meet. If they do not, there is no contact. Of 109 flights that pass a block of a metre within 4 to 20 mm, 43 were disturbed before, 9 of them by more than 30 percent of their speed. Now it is none. For what hangs on a joint the way is not known, so there the plane stays.

  Something else can turn one of the two aside within the step, and then they do meet. So after the step the pairs without a contact are looked at again. Those that are inside each other are moved apart, the deepest first, and meet in the next step. In 48 closed rooms with forty lively balls each, 14 pairs were at some time more than a centimetre inside each other, and 16 when every pair had its contact. With balls that are twice as fast it is 127 and 157.
- **Energy is no such law,** except for things with a bounce of 1 in a closed room, see above. When two tons run into a light crate at 12 m/s, four substeps make up to a tenth more of it in one step. That hides every fault. With 16 substeps the sum of it is ten times smaller.

## What chance does to these numbers

A pile is chaos. A change in the last digit of the stiffness gives another pile, and one run says little. So `phys3_check.main` measures 24 of each. Forty runs with tiny changes, for the solver before and after the direct joints:

| Measure | Before: median, mean, worst | Now: median, mean, worst |
|---|---|---|
| Ragdolls that fall 13 m: widest gap, mm | 69, 68, 76 | 5.7, 5.8, 14 |
| Bowl: deepest overlap from second 2 to 10, mm | 23, 28, 75 | 20, 24, 74 |
| Bowl: bodies awake after 10 s | 0, 3, 125 | 0, 3, 76 |
| Pile of 300: deepest overlap from second 1 to 6, mm | 23, 24, 41 | 16, 18, 45 |
| Pile of 300: bodies awake after 6 s | 18, 22, 45 | 18, 20, 57 |
| Pile of 300: steps until all sleep | 463, 589, never in 2,000 | 484, 586, never in 2,000 |

And 72 runs each before and after the changes for speed below, where no other number is given:

| Measure | Before: median, mean, worst | Now: median, mean, worst |
|---|---|---|
| Bowl: deepest overlap from second 2 to 10, mm | 25, 28, 114 | 22, 26, 107 |
| Pile of 240 to 311: deepest overlap from second 1 to 6, mm | 15, 16, 43 | 18, 17, 31 |
| Pile of 240 to 311: bodies awake after 6 s | 17, 19, 71 | 15, 19, 53 |
| 96 piles: steps until all sleep | 500, 627, two never in 2,400 | 462, 522, 1,626 |
| 24 crooked towers of 20, 8 substeps: drift in 50 s, mm | 5.0, 5.1, 6.7 | 4.8, 4.8, 5.5 |

A straight stack is chaos too. Nothing but rounding tells it which way to lean, and one run of ten straight boxes swayed by 10 mm before and by 21 mm after. Forty-eight stacks that began a little crooked swayed the same in both, to within half a percent.

Turning the normals of a carried contact with the bodies changed none of these numbers. Solving every second pass backwards made all of them worse, and no pile fell asleep any more: each substep starts from what the last one ended with, and that only fits when the order stays.

The GJK separation filter below changes a hull's speculative shell near corners. Its Euclidean distance can
exceed the margin when every face and edge plane of SAT is still within it. These are separated shapes,
so rejecting them is valid, but the changed speculative contacts can change how a heap lands.

Before accepting it, the same bowl of 100 mixed shapes and three exact ragdolls was run on seeds 1 to 32
with and without the filter. The unchanged version was also run on seeds 33 to 64 to measure the spread
between starts. Each sample records overlap from second 2 to 10, joint gap and energy through second 10,
and the first rest through second 40. The old code is `2405a1418c78956b3af469208db9d9bd06fc133e0211e7c022ae047aa1ea64a1`.
`blood run --release phys3_check.main -- seeds 1 32` prints the samples; `33 32` selects the disjoint group.
`examples/phys3_check/compare_seeds.py` compares the three saved CSVs.

| Measure | Before: median, mean, worst | GJK filter: median, mean, worst | Before, other seeds: median, mean, worst |
|---|---|---|---|
| Deepest overlap, mm | 22.258, 20.653, 33.166 | 22.258, 21.238, 47.496 | 23.405, 25.928, 63.829 |
| Mean overlap at 10 s, mm | 0.254, 0.253, 0.326 | 0.247, 0.249, 0.308 | 0.243, 0.243, 0.289 |
| Widest joint gap, mm | 2.806, 3.643, 12.103 | 2.860, 3.735, 12.821 | 2.445, 3.282, 9.603 |
| Awake at 10 s | 0, 11.062, 126 | 0, 11.438, 126 | 0, 7.750, 125 |
| Energy at 10 s, % of initial | 12.276, 12.257, 14.132 | 12.276, 12.279, 14.139 | 12.301, 12.370, 13.699 |
| Peak energy above initial, % | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| First rest, s | 7.550, 8.040, 22.383 | 7.383, 7.979, 22.383 | 7.567, 8.040, 12.017 |

All 96 bowls slept before 40 s. The largest distance between cumulative distributions is 0.031 for
overlap after the change, against 0.219 between the two unchanged groups; for joint gap it is 0.062
against 0.156. The other measures are also within the spread between the unchanged groups, and no
energy gain was seen. This sample supports accepting the speed gain; it cannot rule out every rare
bad pile. A worst case by itself is not a quality gate for a chaotic scene.

## Speed

The [2 January 2027 measurement record](../../docs/design/research/phys3-heap-ragdoll.md)
repeats the retained heap and crowd comparison on current source, with one-core
cycles, noisy all-thread observations and two rejected solver experiments. No
runtime change from those experiments is retained.

The [cycle and work attribution](../../docs/design/research/phys3-cycle-attribution.md)
locates the later one-core gap, counts contact reuse and solver passes, and records
the limits of assigning it to quality or avoidable work. It changes no solver code.

A step of 5,000 boxes goes through about 10 MB of data. The arithmetic is quick. The wait for memory is what costs, and all the more when other programs use the same cache. Most of the points below are about that.

- **Eight at once.** Contacts whose bodies differ are solved together in lanes of eight, with SIMD. So is what each body needs before the solver and after it.
- **Eight edge arcs.** A hull keeps the directions and neighbouring normals of eight edges together. The separating axis test rejects their arcs on the unit sphere together, then measures the survivors in their original order. Contact points and their identities stay the same. The table follows from the hull and is rebuilt when a saved hull is read.
- **A plane that proves separation.** Before hulls go through the full separating axis test, GJK looks for a support plane further away than the margin. It stops as soon as one proves that, without finishing the closest points. Other hulls still get the full test. Queries that ask for closest points still get the exact answer.
- **Eight soft joints.** Crowd joints have colours in which no two share a body, then lanes of eight within each colour. Their geometry and inverse masses are prepared before the first warm pass and again after the bodies move, and reused while only speeds change. Placement also works in eight lanes: rotations, arms, tensor inverses and hinge frames, with scalar angle functions. It keeps the scalar order of products and sums; the fused operations of the solve would round differently. Relaxation prepares the pose of the following warm pass too, so that pass reuses it. A new step discards this cache. This later reuse keeps every bit, including impulses; a reference test forces the old preparation and compares four substeps. Exact trees keep their solver and its order. Loops stay on the scalar path, as does a joint for which all 64 colours are used. The order and rounding of the crowd change with the lane solve, so its recorded runs can end differently.
- **Only sweep what can stop a body.** Without a kinematic body, only a bullet has anything to hit in the tree of moving bodies. The others skip that search. Fixed ground is still swept, and joined bodies still stop together.
- **One plane, two numbers.** All points of a contact patch lie across its normal. The arm of a point is the arm of the middle and two lengths along the tangents, for both bodies. A push then takes two multiplications where it took twelve.
- **Blocks.** Bodies are split by place into blocks of at most 320, which can be solved on different threads. Contacts between blocks and all joints wait for a sequential part, the seam. The split depends only on the bodies, so one thread and many give the same bits.
- **A substep in one visit.** Without joints a block does both passes of a substep at once. The second pass finds the contacts in the cache of its core, and threads meet once in a substep and not three times.
- **Pairs in the order of the blocks.** A job goes on with bodies it has just seen.
- **A budget of movement.** A pair of shapes is looked at again only after the two have moved 3 mm against each other. What they do together does not count. Until then its contacts follow the bodies.
- **A tree that trades branches.** The tree of boxes swaps a child with a grandchild when that makes a box smaller (Kensler, 2008). Before, it evened out the heights, and after the boxes had landed a search went through 280 nodes. Now it goes through 60. Neighbours are put in the order of their numbers, so the shape of the tree has no say in the result.

5,000 awake boxes on an otherwise quiet Ryzen AI 9 HX 370, before and after these changes. Medians of five runs before, and of three after:

| Step, ms | Before: median, p95 | Now: median, p95 |
|---|---|---|
| One thread | 6.46, 8.75 | 4.89, 6.70 |
| All threads | 2.97, 4.01 | 2.50, 2.84 |

Other programs on the same processor can double these times.

With 2,000 mixed bodies, 240 steps and one thread on the same quiet Linux server, the GJK filter takes
3.568 ms a step where the preceding version takes 4.798 ms; Bones takes 1.944 ms. These are the lower
quintiles of five run medians, with old, new and Bones interleaved and the order reversed every other
round. The gain is 26 percent, and the result is still 1.84 times Bones. A conservative variant that
also required a face from the original SAT set to prove the gap kept the old trajectories, but in
a quiet repeat took 4.923 ms against 4.810 ms, so it was discarded.

For 60 ragdolls, scalar preparation of the soft joints took about 0.448 ms a step, while their SIMD
solve took 0.120 ms. Reusing the relaxation pose at the next warm pass reduces eight preparations
per step to five. In five alternating runs of 240 steps on the same server and one thread, the lower
quintile of step medians falls from 2.001 to 1.829 ms; Bones takes 0.640 ms. The heap's final positions,
joint gaps, overlap and energy stay the same. Exact joints, movement and the remaining contact work
still put this workload at 2.86 times Bones.

Making placement eight-wide gives another gain. Five interleaved old, new and Bones runs of 240
steps, one thread, lower quintiles of run medians:

| Ragdolls | Scalar placement, ms | Eight-wide placement, ms | Bones, ms |
|---|---|---|---|
| 60 | 1.886 | 1.772 | 0.661 |
| 160 | 3.610 | 3.177 | 1.361 |

These are gains of 6 and 12 percent. The reference checks arms, frames, inverse masses and angles
exactly against scalar formulas, including large rotations and groups of one, three and eight.
The final height, drift, joint gaps, overlap and energy summaries match the preceding version in
both workloads. That version is `83239c82bb4ffd6ee21c1b99c2b857e48499f531ac1841f79a9c4d8da9eae2aa`.

### Remaining distance to Bones

The requested speed targets are not reached. These are repeated measurements on the same Linux
server: five alternating runs of ours and Bones, the order reversed every other round, with the
lower quintile of each run's median step reported. The heap and ragdolls run for 240 steps, the
pyramid for 600. Other jobs were held off during each timing window.

| Scene | Threads | Ours, ms | Bones, ms | Ours / Bones | Target |
|---|---|---|---|---|---|
| Mixed heap, 2,000 bodies | 1 | 3.556 | 1.959 | 1.82 | 1.2 |
| Mixed heap, 5,000 bodies | 8 | 5.541 | 2.621 | 2.11 | 1.2 |
| Pyramid, 820 boxes | 1 | 0.717 | 0.468 | 1.53 | 1.2 |
| Pyramid, 820 boxes | 8 | 0.739 | 0.382 | 1.93 | 1.2 |
| 60 ragdolls | 1 | 1.772 | 0.661 | 2.68 | 2 |
| 160 ragdolls | 1 | 3.177 | 1.361 | 2.33 | 2 |
| 160 ragdolls | 8 | 3.278 | 0.918 | 3.57 | 2 |

The first heap row is the instrumented GJK version `d00851c567d666d0df3e92ec756940e93add8bf33629e71f5f74178b1ccc2216`;
the other heap and pyramid rows are `83239c82bb4ffd6ee21c1b99c2b857e48499f531ac1841f79a9c4d8da9eae2aa`.
Their heap code is unchanged by the later placement work. The ragdoll rows are
`45e88efcbdea48af6f212c905dd6ec345338011e410b9f39c7969dc13983e070`.

The heap's phase means, from the selected lower-quintile runs of the first row, show two large
differences. Means include the early expensive steps and do not add up to the median above.

| Phase | Ours, ms | Bones, ms |
|---|---|---|
| Broad phase and pairs | 0.313 | 0.186 |
| Narrow phase | 1.791 | 0.738 |
| Preparation | 0.451 | 0.270 |
| Solver | 1.694 | 0.555 |
| Movement | 0.322 | 0.052 |
| Rest and other bookkeeping | 0.007 | 0.078 |

Some bookkeeping sits in another phase in Bones, notably synchronising its broad-phase tree.
That does not account for the narrow-phase and solver gaps.

- **More solver work for heavy loads.** Of 240 heap steps, 58 take four substeps, 73 take eight,
  and 109 take sixteen: 10.67 on average, against Bones' four. The connected strained island exceeds
  1,024 bodies, so the whole space follows. A diagnostic cap of four brings the solver mean to
  0.603 ms, close to Bones' 0.555. It also leaves 13,655 J of motion at the end against 5,137 J with
  the default, and changes the heap. This is not a reason to remove the automatic support of heavy loads.
- **Full collision queries.** Three alternating instrumented runs find about 3,944 full pair
  refreshes per step and 1,098 hull-kind queries, which cost about 1.21 ms in the least disturbed run.
  Carrying 2,201 contacts costs 0.066 ms; the check for speculative contacts that miss costs 0.067 ms.
  Bones' 1,350 collision wrappers cost 0.343 ms. Its 4,333 cached-axis rejects mostly correspond to
  our roughly 4,200 empty pairs skipped by their movement budget, so that count is not all extra saved work.
  A saved axis and face-proof prototype gave only about two percent before GJK and was dropped.
  Packed vertex searches also gave no repeatable worthwhile gain and were dropped.
- **Exact joints and the serial seam.** In three current 60-ragdoll profiles, exact velocity solves
  cost about 0.249 ms and position repairs 0.170 ms. Those keep the first four people and all chains
  precise. All joints and contacts between blocks still meet in the serial seam, which limits the
  benefit of eight threads for a crowd.
- **Movement that keeps those joints and thin things safe.** Per 60-ragdoll step, body landing costs
  about 0.021 ms, collider placement 0.026, writing bodies, colliders and their tree entries 0.047,
  and the wall sweeps of joined trees 0.068. The tree stops together, so no limb is torn off at a wall.
  Recomputing a midpoint rotation costs only 0.003 ms of this; keeping another per-body cache for it
  is not justified. These counters add a little overhead: the whole movement phase is about
  0.178 ms with them, against 0.164 without them.

All 202 `phys3` tests and all 68 `phys3_check` tests pass on the final implementation. The 16 quality
rows over 32 starts are identical before and after the last two joint optimisations. The GJK
quality comparison and its spread between starts are recorded above. No speed target was met by
reducing the precision of exact joints, skipping wall protection, or disabling heavy-load support.

### Whole-step scheduling audit

The named repository workloads above have new local baselines; their sources are not the old
Linux comparison sources. A soft-joint scheduling prototype remains unmerged on
`feature/swarm-3-phys3-seam`, at
`01699cdcdf9523d2e64418cb36be331c724ce4afc8a4f8912855481f568d136a`.
It connects the existing SIMD batches by every nonzero writable body slot and packs twenty
independent components into four private jobs. Lanes and each body's batch order stay the
same. A cutoff of 128 batches leaves the 5/20/60-person controls on the original solve path.
Safe warm-start fusion and narrower copies improved earlier attempts with one job per
component, separate warm jobs and complete motion copies, but the result did not justify
merging the extra code. Serial Heavy execution also lacks a runtime-width hint and would
still gather groups above its 1,000-awake-body threshold.

Five alternating comparisons on Windows used 160 ragdolls, 240 steps and eight actual threads
pinned to the same eight physical cores. The order of the frozen solver, the prototype and
both diagnostic carriers was reversed every other round. Other engine jobs were held off;
the initial five-second system CPU mean was 11.3 percent. All twenty final digests were
`11008120242912189717`. The frozen source was the workload-only commit
`11fbc22c240afb6ad61b0583267ddeeee74490db6d0453000ab6d8d4986159ed`;
its `phys3` and `phys3_check` sources also match `3736d3b4`.

The uninstrumented medians of run medians were 4.354 ms for the frozen solver and 4.171 ms
for the prototype. Their medians of run means were 4.463 and 4.232 ms. This is still far
short of making eight threads a third faster than one. Earlier paired process-cycle runs
also found about sixteen percent more aggregate cycles on eight threads for the prototype.

The table gives additive means from paired round two, chosen because its uninstrumented
baseline mean was the median of the five. Owner work is all on one thread. Worker-round
wall time includes dispatch, waking threads, staggered starts, kernels and joining them;
none of that wait is missing from the totals. That round's uninstrumented means were
4.463 and 4.155 ms, against the profiled 4.378 and 4.070 ms. This roughly two-percent
variation limits the precision of small differences. Another frozen diagnostic run had
54 steps over 10 ms, with a maximum of 308.6 ms; its raw samples were retained. Wall clocks
alone do not establish the cause of those stalls.

| Part, in step order | Prototype owner, ms | Prototype worker rounds, ms | Prototype total, ms | Frozen total, ms |
|---|---|---|---|---|
| Broad phase and pairs | 0.117 | 0.057 | 0.174 | 0.181 |
| Narrow phase | 0.028 | 0.056 | 0.084 | 0.088 |
| Preparation | 0.332 | 0.062 | 0.394 | 0.316 |
| Solve and substeps | 1.762 | 0.965 | 2.727 | 3.094 |
| Movement, landing and wall protection | 0.603 | 0.036 | 0.638 | 0.654 |
| Rest and events | 0.040 | 0 | 0.040 | 0.035 |
| Probe and other bookkeeping | 0.012 | 0 | 0.012 | 0.010 |
| Whole step | 2.894 | 1.176 | 4.070 | 4.378 |

The old serial soft-joint passes cost 1.044 ms in this round. The prototype's corresponding
service costs 0.784 ms:

| Soft-group cost | ms per step |
|---|---|
| Critical worker-kernel time | 0.260 |
| Dispatch, start spread and join residual | 0.142 |
| Building the group plan | 0.073 |
| Gathering input motions | 0.070 |
| Publishing velocities and joint impulses | 0.239 |

Of the 0.142 ms residual, 0.116 ms is measured before the first callback or after the last.
The group jobs are fairly even: their maximum kernel duration is only nine percent above
their mean. Only four jobs execute at once, despite the twenty independent components.
Planning and transfers, then the short jobs' meeting costs, consume most of their expected
gain. Cache stalls, thread preemption and memory traffic cannot be separated by these wall
clocks. The ordinary contact blocks are less balanced, with maximum durations about three
times their mean; this audit changes no contact work.

Exact-tree velocity solves and repairs cost 0.849 ms on the owner. The following are
subtractions on the same recorded trajectories, not simulations with joints disabled:

| Optimistic estimate | This round, ms | Median of five run estimates, ms |
|---|---|---|
| Exact solves and repairs free | 3.221 | 3.271 |
| Exact work four times as fast, no added overhead | 3.433 | 3.483 |
| Soft kernels and exact solves free, today's handoffs retained | 2.961 | 3.010 |
| All joint service free, including preparation, planning, transfers and complete dedicated group rounds | 2.217 | 2.253 |

The last row ranges from 2.217 to 2.528 ms across the five runs; the row above it from
2.961 to 3.408 ms. Joints are theoretically enough work to remove, but the current handoffs
leave almost no room near 3 ms for real joint kernels. Even free exact-tree solves do not
close the gap. The decision is to keep the measurements and the isolated prototype, and
not add exact-tree jobs to this exchange scheme. A different ownership or movement plan
needs its own evidence before more scheduling code is added.

### Movement and preparation ownership

Reading the paths and a separate sizing profile found no crowd-wide fallback to serial landing.
`load_hefts`, each block's contact preparation, `land_eight`, initial fixed-wall sweeps and
collider placement already run on private worker storage for both heaps and crowds. The owner
then applies body and collider fields, mutates the shared box tree and moved list, checks
moving obstacles, and stops joined trees. A joined tree is one stopping unit. Later moving
queries may observe earlier stops, so those operations cannot simply be run together.
Sleep islands, touched lists and contact/break events are separate shared owner work.

Three alternating frozen/diagnostic rounds on eight actual threads, with reversed order in
the second, used 240 steps of each named workload. All twelve final digests match. The
diagnostic source was restored byte for byte. These are median run means from a shared
machine, useful for sizing work rather than accepting a small speed gain.

| Work, ms per step | 160 ragdolls | 5,000 mixed bodies |
|---|---|---|
| Apply body/collider fields and update the shared tree | 0.279 | 0.533 |
| Stop joined trees at walls | 0.329 | 0 |
| Scan moving obstacles and bullets | 0.007 | 0.025 |
| Entire parallel landing round, including its waits | 0.054 | 0.409 |
| Grow all joint trees, including all mass matrices | 0.069 | Less than 0.001 |
| Split bodies into blocks | 0.034 | 0.142 |
| Stable partition of pairs | 0.037 | 0.036 |

On average 812 crowd colliders and 2,414 heap colliders need new tree boxes each step.
Those updates share ancestor bounds, tree rotations and root/free links. Plain body and
collider fields are independent, but publishing them through the current private-desk
interface without extra copying would require a wider ownership change.

Two smaller candidates avoid work on any number of threads. `grow_trees` builds weights
for 1,760 seam slots before retaining only 44 exact-tree bodies; even making that entire
function free saves less than 0.069 ms. Fixed-wall sweeps can also reject distant bodies
before reconstructing their detailed swept geometry. All crowd joined-tree wall work is
only 0.329 ms. Making both whole operations free would save less than 0.398 ms, below the
0.5 ms scheduling target. For the heap, even removing its complete landing round would
save 0.409 ms, below ten percent of its 5.257 ms frozen mean. Missed-overlap repair sometimes
builds geometry before finding that both bodies are immovable, but costs only 0.0001 and
0.0002 ms here. It cannot close the target. Thread scheduling is therefore left as it is;
the two small avoidance candidates are separate from that decision.

### Avoiding distant fixed-wall work

Two small avoidance changes were measured independently: building mass matrices only for
exact-tree bodies, and rejecting a distant body before rebuilding its fixed-wall sweep.
The matrix change was dropped: its median paired cycle gain for 160 people was 0.49 percent,
below the old-version bookends' 2.22 percent noise. There was no reliable gain in the controls.

The retained proof applies to one centred collider with no local rotation or centre-of-mass
offset. Its reach encloses the shape; three times reach also covers the old endpoint boxes'
angular padding, at most pi/2 times reach, plus `STOP_AT`. The bound includes both the stated
destination and the sweep's reconstructed endpoint. Offset and compound shapes use the
original path. No hit, joint arithmetic, wall protection or thread scheduling is changed.

Five reversed-order rounds used one actual thread on one physical core, with old-version
runs before and after each round, and independent matrix-only, bound-only and combined
carriers between them. The initial five-second CPU mean was 9.3 percent. Each run has 240
steps. Process cycles subtract a one-step setup control; each effect compares with the
geometric mean of its two old-version bookends. Noise is their median absolute log drift,
expressed as a percentage. Times are medians of ten old-version run medians and five bound
run medians. All final digests match; stalls and drift samples were retained.

| Workload | Old median, ms | Bound median, ms | Paired cycle gain, percent | Bookend noise, percent |
|---|---|---|---|---|
| 5 ragdolls | 0.891 | 0.905 | 1.69 | 2.36 |
| 20 ragdolls | 1.273 | 1.266 | 1.31 | 1.38 |
| 60 ragdolls | 2.478 | 2.436 | 1.68 | 0.68 |
| 160 ragdolls | 4.705 | 4.265 | 5.95 | 2.22 |
| 2,000 mixed bodies | 5.777 | 5.607 | 2.53 | 7.24 |

The 60- and 160-person cycle gains exceed their measured noise. The 5/20-person controls and mixed heap do not
support a reliable change, and the 5-person wall median is slightly higher within that
noise; these measurements do not certify a zero one-thread cost there. Complete archives,
including joint/contact impulses, match the frozen serial solver after each of 240 steps
of all five workloads on each of 1, 2, 3 and 8 threads: 4,800 archive pairs for the final
bound-only source. Deliberately shrinking the bound to `STOP_AT` fails the running thin-wall
test where a fast body's edge hits a wall that its centre misses.
All 328 release tests in `phys3` and `phys3_check` pass, with no skips or refusals, and all
sixteen quality rows on the same thirty-two starts are byte-identical to the frozen table.

## Choices that follow

- **No EPA.** Every core is a point, a segment or a solid with flat faces. For those the separating axis test gives the exact depth, so a search with an expanding polytope would add nothing.
- **Spin follows from angular momentum.** The solver holds each inertia tensor still for a step, at the rotation the body will have halfway through. After the step the spin is worked out again from the angular momentum. Gyroscopic motion comes out of that by itself, and a tumbling brick keeps its momentum.
- **What the game moves turns about its own place.** A kinematic body has no use for a centre of mass. So a door has its hinge where its pose is, and its collider beside that. Whatever asks how fast such a thing goes, asks for the way of the collider, because the hinge stays where it is. Otherwise balls fly through a bat. When it comes loose, the velocity that the game gives is that of its centre of mass, as for any dynamic body.
- **Triangles are solid from one side,** the side from which their corners run anticlockwise.
- **Fast bodies are swept against the level and against kinematic bodies,** as seen from the thing in the way, so a door that comes toward them counts too. A body flagged `bullet` is also swept against other bodies. The sweep moves the body back to where it would touch, so it loses the rest of that step. Bodies that hang together are moved back together.
- **A shape with corners turns by at most a quarter turn in a step,** 15 turns a second at 60 steps a second. A ball has no such limit.

## Sources

- Erin Catto, [Solver2D](https://box2d.org/posts/2024/02/solver2d/), 2024, and his talks on soft constraints (GDC 2011) and gyroscopic motion (GDC 2015).
- Matthias Müller, Miles Macklin, Nuttapong Chentanez, Stefan Jeschke, Tae-Yong Kim, "Detailed Rigid Body Simulation with Extended Position Based Dynamics", 2020.
- Chris Giles, Elie Diaz, Cem Yuksel, "Augmented Vertex Block Descent", 2025.
- David Baraff, "Linear-Time Dynamics using Lagrange Multipliers", SIGGRAPH 1996, for solving a tree of joints.
- Khaled Mamou, "Volumetric Hierarchical Approximate Convex Decomposition", in "Game Engine Gems 3", 2016, for cutting a solid into convex parts.
- Elmer Gilbert, Daniel Johnson, Sathiya Keerthi, "A fast procedure for computing the distance between complex objects in three-dimensional space", 1988.
- Dirk Gregorius, "The Separating Axis Test between Convex Polyhedra", GDC 2013, for the test of edge pairs on the Gauss map.
- Christer Ericson, "Real-Time Collision Detection", 2005, for closest points on segments and triangles.
- Andrew Kensler, "Tree Rotations for Improving Bounding Volume Hierarchies", 2008.

Apart from the Solver2D page, which was read for this comparison, these are cited from memory. The physics sources of Bones were read for the later speed comparison. The lane solvers here follow this package's scalar formulas; no Bones code was copied.
