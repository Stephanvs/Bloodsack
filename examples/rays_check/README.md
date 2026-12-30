# rays_check

Checks `engine/rays` against a search through every triangle and against what the renderer draws, on Direct3D 12 and on Vulkan, and measures it.

## Commands

```sh
blood run --release rays_check.main -- few               # twelve rays with few steps, with the validation layer. Run this first after a change to a shader
blood run --release rays_check.main -- look OUT.png light
blood run --release rays_check.main -- look OUT.png compare      # where rays and renderer differ, eight times brighter
blood run --release rays_check.main -- mirrors OUT.png mirrors   # the pass that the package doc of engine/rays shows
blood run --release rays_check.main -- speed vulkan
blood run --release rays_check.main -- worst direct3d12 64 64    # a picture in which every ray gives up. Try it small first
```

`blood test examples/rays_check -k "on the CPU"` runs the tests that need no graphics card. They walk the buffers that the layer sends, on a simulated card.

## Results

| | |
|---|---|
| Another surface than the one that was drawn | 0.3 of 10,000 pixels, at edges. With a bush before the camera 4.0: the renderer draws a leaf as often as it covers a pixel, and a ray asks one point |
| Normals that differ by more than 0.02 | 3.5 of 10,000 pixels |
| Mean difference in colour | 0.0046. Pictures for rays all have one size, and a ray reads them at one point, so the borders of squares differ |
| Steps of a ray in the yard | 19 on average with 80 crates, 167 at most |

`yard.blood` has one of everything that a ray can meet: a ground, crates, a ball with a normal map, a lamp, a pane of glass, an arm that bends, and a bush of leaves with holes. `coarse.blood` shows how virtual geometry takes part.
