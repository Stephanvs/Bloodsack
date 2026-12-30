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

A tower of twenty boxes is near the point where such springs let it buckle. With 4 substeps its top sways by up to 26 cm and does not come to rest within a minute. With 8 substeps it stands, overlaps by 1 mm, and is back in its place to a millimetre after a minute. Use `space.config.substeps = 8` for more than a dozen heavy things on each other. Contacts that become stiffer under load were tried as well. They made towers fall, because a contact that gives way no further also stops pushing a leaning tower back.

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

A joint that closes a loop is solved on its own, with a spring, before the trees. A light limb under a heavy rock is still the weak spot: the contact is as soft as the limb is light, and a rock of 300 kg sinks into an arm by one or two centimetres.

## What else keeps things still

Three defects were found by asking why a pile would not fall asleep. Each looked like a weak solver, and none was one.

- **Points that change their identity.** Two turned boxes meet in up to eight points, and a manifold holds four. A fresh choice in every step flips between equals and loses the stored impulses. A manifold now keeps its four points while they still exist and still cover the area.
- **Three names for one contact.** On rolling ground the triangle's face, the box's face and a pair of edges are nearly equally good. When the box leans less than 25 degrees from the triangle, the contact is now always the triangle's face.
- **Impulses at two places.** The solver holds contact arms still during a step while the bodies move on. Each impulse between two moving bodies now gets the arm it really has, which keeps the pair's angular momentum to about 0.01 percent in hard collisions.

A fourth cause lies in no single part. Pushing out an overlap lifts a box a little, and on a bump that feeds a rocking of a few millimetres at 6 to 9 cm a second, forever. A body therefore also counts as still when it stays within 8 mm of one place and moves slower than three times `Config.sleep_below`.

## What has to hold whatever happens

A space remembers much from step to step: impulses, contacts, who sleeps. All of that only saves work. So a step has to end almost the same in a space that has forgotten everything. `laws_tests.blood` holds the code to that and to four more laws, in chance scenes where things are thrown, frozen, taken apart and made heavier. Each of these faults broke one of them:

| Fault | What a player saw |
|---|---|
| For the solver a sleeping body was a wall, until something touched it | A ball of 1,500 kg bounced off a sleeping crate of 24 kg, and the crate left with nine times the speed of the ball |
| Impulses stayed when a body got another mass | Two tons that became two kilograms jumped up at 8.6 m/s |
| A new shape moved the velocity of a body that was still being built | A fan of two blades fell 2 m in a second |
| Contacts kept the old centre of mass after `attach` | A crate with a heavy block at its side did not tip over |
| A frozen body kept its number in a neighbouring block | Crates sank into frozen ones, and strangers were pushed. Only with more than 320 awake bodies |
| When the cut of two faces left nothing, the shapes counted as 3 cm apart | Two boxes sank into each other for some steps, corner to corner. Of rocks that overlapped by a few millimetres, one pair in 120 had no contact |
| Some rocks were not closed | One hull in 20,000 had a corner a metre outside one of its faces |

- **A blow wakes in time.** What will be hit within a step wakes before the solver starts. It then meets its neighbours in the same step, and the blow goes on, also through joints. What is hit moves on together with what hit it, with the momentum that the two had and in the same direction. So the speed falls with the mass that moves, and each gap takes its time. In a row of crates a centimetre apart, one that comes with 3 m/s wakes the first three, and one with 12 m/s the first six. A bullet, a pebble and a football that hit a stack of four in a level of 256 crates wake 4, 4 and 8 of them. A blow is followed through at most eight bodies that were awake already. Something beyond the margin of 2 cm is not seen in that step, whether it sleeps or not.
- **The exact distance has the last word.** When the cut of two faces leaves nothing, the distance by Gilbert, Johnson and Keerthi decides. Two shapes without a contact are further apart than the margin.
- **Energy is no such law.** When two tons run into a light crate at 12 m/s, four substeps make up to a tenth more of it in one step. That hides every fault. With 16 substeps the sum of it is ten times smaller.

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

## Speed

A step of 5,000 boxes goes through about 10 MB of data. The arithmetic is quick. The wait for memory is what costs, and all the more when other programs use the same cache. Most of the points below are about that.

- **Eight at once.** Contacts whose bodies differ are solved together in lanes of eight, with SIMD. So is what each body needs before the solver and after it.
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

## Choices that follow

- **No EPA.** Every core is a point, a segment or a solid with flat faces. For those the separating axis test gives the exact depth, so a search with an expanding polytope would add nothing.
- **Spin follows from angular momentum.** The solver holds each inertia tensor still for a step, at the rotation the body will have halfway through. After the step the spin is worked out again from the angular momentum. Gyroscopic motion comes out of that by itself, and a tumbling brick keeps its momentum.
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

Apart from the Solver2D page, which was read for this comparison, these are cited from memory. No library's source code was read or ported.
