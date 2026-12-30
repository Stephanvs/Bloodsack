Loading files into typed assets. Namespace `assets`.

A game names a file and gets a handle. A model, a picture, a sound or a list of them is loaded over many frames, so no frame waits for it. The package has no capabilities, no FFI and no clock: the store says which files it wants, and the host reads them. `engine/assets/api.md` lists every name.

# One picture

{{one picture}}

# A model with its textures

Pictures that a model names are loaded with it. `texture` finds the one that a slot of a material names.

{{a model with its textures}}

# A loading screen with a bar

A file whose name ends in `.list.json` names what belongs together. The list is ready when all of it is.

{{a loading screen with a bar}}

# Five mistakes that are easy to make

`store.problems()` says what is wrong and what to do. Show it on the screen while you build a game. A test can say `assert store.problems() == []`.

1. **Nothing ever appears.** The game never calls `exchange`. "1 file is asked for, and nobody has read one yet. Call `exchange(mut cx.files, mut cx.problems)` on the store once in each `fixed_update`"
2. **It works here and not on another computer.** The name has other capital letters than the file. "`art/hero.png` cannot be read: there is no `art/hero.png` in the asset folder. There is a `art/Hero.png`, so write that or rename the file"
3. **The type does not fit the file.** "is a PNG picture, and it was loaded as `Sound`. Write `load<assets.ColorTexture>("art/Hero.png")`"
4. **The path is one of this computer.** "`C:/art/Hero.png` is not inside the asset folder. Move the file into the folder and write the path from there"
5. **A handle is used with a store that did not give it out.** `store.state(handle)` says: "handle 0 belongs to another store. Call `load` on this store and use the handle it answers"

`blood run --release asset_check.folder.main -- ASSETS SOURCES` looks through a whole project: what is missing, damaged, never used, too large, slow to load or baked from an older file.

# What it reads

| Type | Files | What you get |
|---|---|---|
| `Model` | `.glb`, `.gltf` | Nodes, meshes, materials, skins, animations, morphs, cameras, lights |
| `ColorTexture` | PNG, JPEG, WebP, BMP, QOI, GIF, PPM | Pixels for the eye, in sRGB, with all mips |
| `DataTexture` | the same | Pixels that are numbers, such as normals and roughness, with all mips |
| `LightTexture` | `.hdr` | Light from all around, as half floats, with all mips |
| `Sound` | WAV, FLAC | Samples from -1 to 1 |
| `Sheet` | `.sheet.json` | Named frames in one picture |
| `MaterialFile` | `.material.json` | A material of its own, which may be `like` another |
| `AssetList` | `.list.json` | Names of what belongs together |
| `Text`, `Bytes` | any | The file as it is. A font goes from `Bytes` to `gui.Font.read` |

Load a normal map as `DataTexture`. As a `ColorTexture` its mips and its numbers would be wrong. A model does that by itself.

# Units

Lengths are metres, `+Y` is up, angles are radians and times are seconds, as in glTF. `(0, 0)` of a picture is its top left corner. Memory is counted in bytes. A budget of work is in nanoseconds.

# Who owns what

The store owns the assets. `get` lends one, so keep the `Handle` and ask again in each frame. A handle is a small value that stays right when its asset is loaded again or evicted. It never names another asset. A handle, a `Want` or a `Work` of another store is refused, and `problems` says so. Name stores that live side by side with `Assets.named("menu")`.

`state` is `Waiting`, `Ready`, `Failed` with the reason, or `Evicted`. `Ready` counts everything that the asset needs, through any number of files. Files that need each other in a circle fail, and the message names the whole circle.

# Changes while the game runs

`reload("hero.png")` loads a file again. The old value stays until the new one is there, and it stays for good when the new file is damaged. `version` rises with each load of an asset. `changes` rises by one when it or anything it needs was loaded.

With `store.watch = true`, `exchange` compares two files in a step with what was loaded from them, and loads again what has changed. That is for the time in which you build the game.

# Files that are ready to use

A baked file holds an asset as the graphics card takes it. The store asks for `hero.png.color.baked` first, and for `hero.png` when that is not there. `sack bake` makes them.

**When is a baked file out of date?** It names the files that it was made from, with a hash of each. After reading it the store asks for those files too and compares. When one differs, the source is loaded in place of the baked file, and `problems` says to bake again. When a source is not there, the baked file counts, because that is a player's copy of the game.

**What does that cost?** One more round of asking, and reading the source. For a picture of 2,048 by 2,048 that is 5.8 MB more to read, and for a mesh of 100,000 triangles 2.7 MB. The hash takes about 0.3 ms for each MB. A finished game sets `store.trust_baked = true` and pays none of it.

**What a bake can do**

| Option | What it saves | What it costs |
|---|---|---|
| `blocks` | Three quarters of the memory of a picture | A mean error of 45.8 dB in BC7, and 7.7 s for 2,048 by 2,048 pixels at `.Best` |
| `small` | 58 percent of the memory of vertices | Positions move by at most a 65,534th of the largest side of the mesh |
| `recipe` | - | A number of your own. Change it when your program changes what it does before it bakes |

Two bakes of the same files give the same bytes. `needs_baking` says whether a file must be baked again, and why. `Assets.manifest` lists what belongs in a finished game, and `Manifest.check` names what is missing or damaged in it.

**Shapes.** This package knows vertices and files. It joins equal vertices (`welded`), takes a new order (`reordered`) and stores simpler versions with their error (`Surface.levels`). It does not know how to find an order or a simpler version. That is the work of `clusters`, which knows no files. A baking program joins the two, and `examples/asset_check/meshes.blood` is one. A knot of 60,000 loose triangles goes from 9.4 MB to 1.1 MB, and the card works out 0.61 vertices for each triangle in place of 3.

# Memory

`store.limit` is the most memory that assets may take, with what is needed to load them. 0 means no limit. `memory()` says what is taken now and what the most was.

What goes first when the limit is reached:

1. What was loaded and never touched.
2. What was touched longest ago.

What never goes: what `touch` named in the last `in_flight` frames, what such an asset needs, and what is on its way. So with a limit, call `touch` in each frame for what the frame shows. Something that was only loaded ahead never pushes out what is on the screen.

A renderer that sets `track_uploads` takes `take_uploads(budget)` in each frame. The smallest mips come first. No call goes over its budget, unless a single row of pixels is longer.

# Limits

- A picture has at most 67,108,864 pixels in all, which is 8,192 by 8,192. Graphics cards take 16,384 on a side.
- Blocks need a card with BC formats. Every desktop card has them. Without `store.blocks = true` the store unpacks them, and a renderer needs to know nothing.
- Large PNG files and plain JPEG files are decoded in steps of 32,768 pixels. A progressive JPEG and the other formats are decoded in one step, which can take longer than a frame when the picture is large. Bake those.
- A glTF file may unpack to at most 512 MB.
- A step of loading takes 1 to 4 ms at most, measured with `asset_check.steps.main`.

# What is left out, and why

- **KTX2 and Basis.** They hold pictures that are packed for the card. Baking does that here from the PNG that the artist has, and no second tool is needed. A KTX2 file is refused with that advice.
- **Meshopt and Draco in glTF.** They make downloads smaller. Baked files with `small` do that, and need no unpacking that takes long. A file that needs them is refused, and the message says to export it without.
- **Fonts.** `gui` reads them from `Bytes`.
- **OGG.** `sound` decodes it while it plays, which is right for music. Load it as `Bytes`.

# Where it comes from

The code is written for this engine. The tables of the block formats in `engine/bc` are from bcdec by Sergii Kudlai (MIT or Unlicense). Directions in the small form use the octahedral map of Meyer, Süßmuth, Sußner, Stamminger and Greiner, "On floating-point normal vectors" (2010). glTF, PNG, JPEG, WAV and Radiance files are read after their published formats.
