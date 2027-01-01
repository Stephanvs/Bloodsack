# Cluster view precision and full-blend endpoints

Blood 0.0.30 changed the math package's vector dot products to use f64
intermediates. The cluster view and its GPU companion require the shader's f32
sums instead. Fourteen view dots and three camera translation dots now use
private f32 helpers. Builder geometry keeps its deliberate f64 arithmetic.

A source-identical 27/30 diagnostic isolated the difference. Input positions,
prepared positions, 72 joint-matrix words, hierarchy vertices, targets and
triangles, and all ten camera word arrays were identical. The packed bake was
59,374 bytes on both releases, SHA-256
`41cfeecd7ab572b685928eb2eee985789c030ea3b5be1c6822023e9f032b977a`.
Only view 4 chose another cut: 27 chose clusters 60 and 61 at blend 0; 30 chose
56 through 59 at blend 255. Changing only the view dots to f32 made the whole
30 report agree with 27.

The finer cut exposed an older endpoint defect. `here + (there - here) * 1`
need not reproduce `there` after posing. The finer surface had two doubled
edges; forcing 27 to choose that same cut reproduced them. This was not a
changed mesh, bake or joint pose.

At full blend, CPU `Packed.pull` and `pull_posed` now return the target position,
normal and UV directly, preserving the previous blended corner's default joint
and weight fields. The GPU position helper returns the target posed position
at blend 1. Both fixed forced reports agree exactly: all ten bent and resting
surfaces are closed, with no doubled edges. Intermediate blends are unchanged.

The companion camera also needs the f32 contract. The regression's clip
translation differed by three ULP with the widened library dot:
3188680499 instead of 3188680496. The private helper restores the shader's bits.

Focused regressions cover the cut boundary, camera translation and exact
full-blend posed surface. Each failed when its original fault was restored.
The dot guard rejects reintroduced library dots in the selected view and
camera files; it leaves the builder's f64 Point dots alone.

Before the separate bundle repair, the preserved patch passed 56 clusters,
57 clusters_check, 31 vgeo and 12 wgpu tests. Four native reference cases also
passed on SDL Direct3D12 and Vulkan, comparing camera and sun selections with
the CPU. The restored geometry files match that tested patch. The dedicated
generator produced 23 native entries. Browser vgeo remains unproven: its eight
existing WGSL translation refusals are retained, not replaced with a claim of
browser support. Full verification remains pending CI.
