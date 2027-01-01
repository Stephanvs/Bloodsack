# A page function

`source.blood` is an author's pure page function. It uses global fine-grid coordinates for height,
holes and four-material coverage. The tool calls it for one finest page at a time and builds the
parent hierarchy from checked child pages.

Its signature is `(assets.GroundBuild, assets.GroundKey) -> assets.GroundPage`, optionally
failing with `assets.BadGround`. The file format belongs to `assets`; the live page cache is
`worlds.GroundStream`.

From the repository root:

```sh
blood run sack_tool.main -- terrain --function ground_source_check.page --pages 8 --out assets/example-ground
```

This makes a 1.024 km square source, 85 immutable page files and `land.ground-index`. Nothing draws
or plays. The default runtime prefetch ring and byte limit can be changed through the stream options.

For a small command-line smoke check use `--pages 1` and an ignored output folder. Do not commit
generated page data. Height pictures use `--heightmap FILE --low METRES --high METRES`: 16-bit binary
PGM or little-endian `.r16`/`.raw`. Raw data defaults to an exact square; give both `--width` and
`--height` for a rectangle. Picture inputs are resampled over the requested square world in bounded
row segments. The index is published only after page, parent and border validation succeeds.
