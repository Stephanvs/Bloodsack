# Why the solver has this shape

`phys3` solves contacts and joints with substeps and soft constraints. Erin Catto calls this method Soft Step. This page says which methods were compared, what one experiment showed, and what follows from the choice.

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

AVBD was compared on paper only. Nobody ran it here. It is the one to try next if large mass ratios matter more than they do now.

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

Stiffer is better up to a limit. When the frequency of a contact goes above a third of the substep rate, stacks of four and five boxes start to rock by themselves and never stop. `Tuning.contact_hertz` is therefore capped at a fifth of the substep rate.

| Substeps | Contacts, Hz | Pile of 300: mean overlap, mm | Chain with 100 times a link's weight at its end: widest gap, mm |
|---|---|---|---|
| 4 (the default) | 48 | 0.23 | 49 |
| 8 | 96 | 0.06 | 16 |

Use 8 substeps for tall stacks, heavy loads on light chains, and cranes.

## What else keeps things still

Three defects were found by asking why a pile would not fall asleep. Each looked like a weak solver, and none was one.

- **Points that change their identity.** Two turned boxes meet in up to eight points, and a manifold holds four. A fresh choice in every step flips between equals and loses the stored impulses. A manifold now keeps its four points while they still exist and still cover the area.
- **Three names for one contact.** On rolling ground the triangle's face, the box's face and a pair of edges are nearly equally good. When the box leans less than 25 degrees from the triangle, the contact is now always the triangle's face.
- **Impulses at two places.** The solver holds contact arms still during a step while the bodies move on. Each impulse between two moving bodies now gets the arm it really has, which keeps the pair's angular momentum to about 0.01 percent in hard collisions.

## Choices that follow

- **No EPA.** Every core is a point, a segment or a solid with flat faces. For those the separating axis test gives the exact depth, so a search with an expanding polytope would add nothing.
- **Spin follows from angular momentum.** The solver holds each inertia tensor still for a step, at the rotation the body will have halfway through. After the step the spin is worked out again from the angular momentum. Gyroscopic motion comes out of that by itself, and a tumbling brick keeps its momentum.
- **Triangles are solid from one side,** the side from which their corners run anticlockwise.
- **Fast bodies are swept against the level.** A body flagged `bullet` is also swept against other bodies. The sweep moves the body back to where it would touch, so it loses the rest of that step.
- **A shape with corners turns by at most a quarter turn in a step,** 15 turns a second at 60 steps a second. A ball has no such limit.

## Sources

- Erin Catto, [Solver2D](https://box2d.org/posts/2024/02/solver2d/), 2024, and his talks on soft constraints (GDC 2011) and gyroscopic motion (GDC 2015).
- Matthias Müller, Miles Macklin, Nuttapong Chentanez, Stefan Jeschke, Tae-Yong Kim, "Detailed Rigid Body Simulation with Extended Position Based Dynamics", 2020.
- Chris Giles, Elie Diaz, Cem Yuksel, "Augmented Vertex Block Descent", 2025.
- Elmer Gilbert, Daniel Johnson, Sathiya Keerthi, "A fast procedure for computing the distance between complex objects in three-dimensional space", 1988.
- Dirk Gregorius, "The Separating Axis Test between Convex Polyhedra", GDC 2013, for the test of edge pairs on the Gauss map.
- Christer Ericson, "Real-Time Collision Detection", 2005, for closest points on segments and triangles.

Apart from the Solver2D page, which was read for this comparison, these are cited from memory. No library's source code was read or ported.
