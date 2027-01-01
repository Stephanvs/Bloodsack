# Point lamps and their bodies

Build and run from the repository root with the pinned Blood compiler and the
native platform dependencies already prepared:

```sh
blood build lamp_body_check.main --dev -o lamp-body-check.exe
python examples/lamp_body_check/check.py ./lamp-body-check.exe ./lamp-body-results
```

The program uses a hidden native Direct3D 12 context and opens no audio device.
It renders fixed scenes at 480 by 320: sand on a box or terrain, a point campfire
at 1.15 metres, and optional source geometry. Dynamic uses 64 frames; the path
tracer uses 256 fixed samples and eight bounces. The check reads linear RGBA16f
HDR values, projects known ground points at one and ten metres, averages 5 by 5
patches and divides out the recorded exposure. These are correctness checks,
not frame-time measurements or browser validation.

The ordinary orange ember is exactly the game's non-emissive ball, stretched
to 0.3 by 0.4 by 0.3 metres around its lamp. Medium and High must retain a near
to far luminance ratio of at least two, and agree with unobstructed path tracing
within two percent at the near patch. The tracer must also light through the
ember. A single four-post lantern model must keep its diagonal shadow; an offset
glowing ball must keep its shadow; a one-metre closed box must stay dark and
produce exactly one named problem. All 16 cases must pass.

The closure policy tests in `engine/render/lamp_bodies_tests.blood` cover the
26-direction test, open-bottom shades, empty rooms, moved sources, the
4097-triangle refusal, retention before a lamp appears, and Basic's empty cache.
The cross-backend limit is 4096 triangles: a 32-band sphere has 3968, so a small
lamp needs no finer shell. One triangle stores three vectors, 36 bytes, for at
most 144 KiB of payload per mesh, plus vector and allocator overhead. Browser
lighting retains eligible rigid opaque arrival meshes before passes consume
them; native lighting reads candidate meshes lazily. Dynamic and active path
tracing request this data; Basic lighting retains none. A larger mesh keeps
casting and names a simpler body or moving the lamp as the remedy.

Last light uses the built-in box (12 triangles), ball (2208) and plane (2) in
the core model store: 79,992 bytes of retained triangle payload on the browser
path. Its terrain and liquid belong to their own layers. The native lazy path
needs only the enclosing ball (79,488 bytes). Per-source closure answers and
frame snapshots add small scene-dependent caches; the figure is not total
renderer memory. Geometry is shared by all instances of a model and replaced
meshes are discarded.

`light2` is unchanged. Its two-dimensional shadow field already permits 0.3
metres of source penetration and a 1.5-pixel offset, so a lamp embedded in its
small visible caster can shine. It has no three-dimensional closure test.
