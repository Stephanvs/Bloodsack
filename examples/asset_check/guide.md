Loading files into typed assets. Namespace `assets`.

A game names a file and gets a handle. A model, a picture, a sound or a list of them is loaded over many frames, so no frame waits for it. The package has no capabilities, no FFI and no clock: the store says which files it wants, and the host reads them. `engine/assets/api.md` lists every name.

# One picture

{{one picture}}

# A model with its textures

Pictures that a model names are loaded with it. `texture` finds the one that a slot of a material names.

{{a model with its textures}}

# A loading screen with a bar

A file whose name ends in `.list.json` names what belongs together. The list is ready when all of it is. Loading takes 2 milliseconds of a frame when you do not say more, which is right while somebody plays. Behind a bar give it more: with 12, 24 pictures of 1,024 pixels and 4 models were there in 88 frames in place of 562.

{{a loading screen with a bar}}

# Five mistakes that are easy to make

`store.problems()` says what is wrong and what to do. Show it on the screen while you build a game. A test can say `assert store.problems() == []`.

1. **Nothing ever appears.** The game never calls `exchange`. "1 file is asked for, and nobody has read one yet. Call `exchange(mut cx)` on the store once in each `update`"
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

A program that was started with `--watch` loads the files of every store again when they change, while the game runs. Any other host switches it on for one store with `store.watch = true`. `exchange` then looks at two files in a step. With 100 files loaded it takes about a second until a new one is there. A file that is still being written is left alone until it holds the same for some steps. A text that changes again within two seconds after that was probably read in the middle, and `problems` says so. A run in which a file changed cannot be played back. It looks at the sources, so after a bake start the game again.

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

Two bakes of the same files give the same bytes. `needs_baking` says whether a file must be baked again, and why.

**Shapes.** This package knows vertices and files. It joins equal vertices (`welded`), takes a new order (`reordered`) and stores simpler versions with their error (`Surface.levels`). It does not know how to find an order or a simpler version. That is the work of `clusters`, which knows no files. A baking program joins the two, and `examples/asset_check/meshes.blood` is one. A knot of 60,000 loose triangles goes from 9.4 MB to 1.1 MB, and the card works out 0.61 vertices for each triangle in place of 3.

# A finished game

`baked_files` gives every file that a finished game reads, also the lists, materials and texts that have no baked form. Whoever packs a game writes them all and needs to know nothing about them:

```blood
let store = assets.Assets.new()
for path in names { store.load_by_name(path) }              // every file of the folder, or one list
// Then read what `take_wants` asks for and call `work`, until `waiting()` is 0.
let files = store.baked_files(blocks: true)
for f in files { write("out/${f.path}", f.bytes) }
write("out/manifest.json", std.bytes.of_str(store.manifest(files).text()))
```

`Manifest.check` names what is missing or damaged in such a folder, and what needs it. `examples/asset_check/ship.blood` does all of it, and bakes only what has changed. `sack pack` does it for a whole game. It writes lists of its own to `manifest.json` and `sack-bake.txt`, so no file at the top of the asset folder may have one of these names.

`load_by_name` passes over a file that ends in `.baked`, because its source brings it. When the source is not in the folder, copy the baked file yourself and name it with `Manifest.add`, as the example does. `sack pack` bakes without options. A baked file that you made yourself, with `blocks` for example, goes into the pack as it is when you put it beside its source.

Files that this package cannot read are packed as they are. A text file is packed byte by byte, whatever its encoding.

# Memory

`store.limit` is the most memory that assets may take: here, on the graphics card, and while they are loaded. 0 means no limit. `memory()` says what is taken now and what the most was.

Call `touch` in each step for what the game shows. What it named in the last `in_flight` frames is in use, and so is what that needs.

- **What is in use stays,** and what is in use and not here yet comes first. Anything else makes way for it, what was not used for longest first.
- **What is only loaded ahead** takes free room, and the room of what nobody has used for a while. So the next level takes the place of the last one, and never pushes out what is on the screen.
- **What does not fit** stops nothing else. An asset that alone takes more than the limit is `Failed`, and the reason names both numbers. It comes by itself when you raise the limit, and after `reload` with a smaller file.
- **What is in use and finds no room** waits, and `problems` says so. `waiting()` does not count it, so a loading screen ends.

A renderer that takes its data from the store does two things in each frame:

```blood
for f in store.take_freed() { release(f.path, f.kind) }     // evicted, so the card may have its memory back
for u in store.take_uploads(4_000_000) { send(u, store.upload_bytes(u)) }
```

It sets `track_uploads` before the first `load`. The smallest mips come first. No call goes over its budget, unless a single row of pixels is longer. The bytes of the pieces stay until the next `take_uploads`, also when their asset is evicted or loaded again before that.

With `drop_uploaded = true` the pixels and vertices belong to the renderer alone, so each asset counts once and not twice. `get` then lends a picture or a model whose arrays are empty, from the first moment on.

**The card is counted by a plan.** Each call of `exchange` is one step of it. What is loaded and evicted follows from these steps and from nothing else, so a recorded run goes the same way on a slow computer, on a fast one and without a window. The store assumes that each step copies `copy_step` bytes to the card, 4 MiB if you say nothing. Set it to what your renderer surely copies in a step. When the renderer is slower than that for a while, the store holds more than `memory()` says, and `held()` is what it really holds. A game must not decide anything by `held()`.

A flight over 1,047 MiB of pictures and models stays under 256 MiB in every frame, with all that the card holds. `blood run --release asset_check.stream.main` shows it on any computer, and `asset_card.stream.main` on a graphics card.

# Limits

- A picture has at most 67,108,864 pixels in all, which is 8,192 by 8,192. Graphics cards take 16,384 on a side.
- Blocks need a card with BC formats. Every desktop card has them. Without `store.blocks = true` the store unpacks them, and a renderer needs to know nothing.
- A glTF file may unpack to at most 512 MB.
- A sound that is loaded with `Sound` is decoded whole, because the game wants its samples. To play one, write `w.sound.mixer.load(mut cx, SONG)`: `engine/sound` reads the file itself and decodes a long one while it plays.

# Files that hold up a frame

Loading goes on in steps of a millisecond or less, so no frame waits for it. Three kinds of files have longer steps, and a frame comes late when one of them loads while somebody plays:

| File | Its longest step |
|---|---|
| A WebP picture of 2,048 by 2,048 | 59 ms, because it is decoded all at once |
| A progressive JPEG of that size | 40 ms, for the same reason |
| A model with a million triangles in one part | 15 ms |

**Bake these files** with `sack bake`, or load them behind a loading page. The longest step of a baked picture of that size took 0.2 ms, and that of a baked model with 100,000 triangles as well. PNG files and plain JPEG files go in small steps by themselves. A GIF, BMP or QOI picture is decoded at once too, and took 3 ms.

This was measured on a busy server on 2026-12-31. `asset_check.steps.main` measures some of it on your computer.

# What is left out, and why

- **KTX2 and Basis.** They hold pictures that are packed for the card. Baking does that here from the PNG that the artist has, and no second tool is needed. A KTX2 file is refused with that advice.
- **Meshopt and Draco in glTF.** They make downloads smaller. Baked files with `small` do that, and need no unpacking that takes long. A file that needs them is refused, and the message says to export it without.
- **Fonts.** `gui` reads them from `Bytes`.
- **OGG.** `engine/sound` plays it: `w.sound.mixer.load(mut cx, SONG)`. For its samples load it as `Bytes`, and `sound.decode` reads them.

# Where it comes from

The code is written for this engine. The tables of the block formats in `engine/bc` are from bcdec by Sergii Kudlai (MIT or Unlicense). Directions in the small form use the octahedral map of Meyer, Süßmuth, Sußner, Stamminger and Greiner, "On floating-point normal vectors" (2010). glTF, PNG, JPEG, WAV and Radiance files are read after their published formats.
