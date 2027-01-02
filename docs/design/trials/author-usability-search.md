ISSUES

# Author search after the newcomer trial

The forty actual queries in the trial, plus `2D lamp` as the missing forty-first dimensional contrast, all have the expected useful name among the first three results. The table test records these expectations, including a game recipe for gems and double tap rather than an invented engine type or detector.

The twenty independent queries below were written before reading the search implementation or index for this task. Their first evaluation scored **9 of 20**. These misses were retained; this set was not used to tune the catalogue or ranking. A hit means that at least one of the first three answers directly serves the recorded intent. A nearby implementation type or a result from the wrong dimension does not count.

Search splits dotted names, underscores and CamelCase, matches prefixes only at a word boundary, requires all meaningful query words, favours author tasks and examples over backend internals, and filters explicit dimensional counterparts. The task source is `docs/find-tasks.json`; the API generator refuses nonexistent public targets. Unquoted multiword queries work too.

## Regression expectations

| Query | Useful name or recipe target, required in the first three |
|---|---|
| `dig` | `worlds.TileMap.erase` |
| `tile` | `worlds.TileMap` |
| `lamp` | `sack.Scene.light2` |
| `shadow` | `sack.Scene.light2` |
| `chase` | `nav.seek` |
| `save` | `sack.Save.keep_max` |
| `dust` | `fx.Stage.burst2` |
| `touch` | `sack.Input.lifted` |
| `light2` | `sack.Scene.light2` |
| `2D` | `fx.slash_hit` |
| `jump` | `phys2.Mover` |
| `collision` | `phys2.Part.stand_on_tiles` |
| `button` | `gui.View.button` |
| `rebind` | `sack.Input.rebind` |
| `gamepad` | `sack.Input.move_side` |
| `particle` | `fx.Stage.burst2` |
| `tiles` | `worlds.TileMap` |
| `dark` | `sack.Scene.light2` |
| `ambient` | `sack.Scene.light2` |
| `remove tile` | `worlds.TileMap.erase` |
| `line of sight` | `phys2.Space.ray` |
| `raycast` | `phys2.Space.ray` |
| `mover` | `phys2.Mover` |
| `point` | `sack.Camera2.to_world` |
| `coordinates` | `worlds.Grid.cell_at` |
| `camera` | `sack.Camera2.to_world` |
| `flash` | `fx.slash_hit` |
| `occlusion` | `sack.Scene.light2` |
| `cell` | `worlds.Grid.cell_at` |
| `worlds.Grid` | `worlds.Grid` |
| `erase` | `worlds.TileMap.erase` |
| `collider` | `phys2.Part.stand_on_tiles` |
| `gem` | `sack.Save.keep_max` |
| `double tap` | `sack.Input.lifted` |
| `aloud` | `sack.Aloud` |
| `effect` | `fx.Stage.burst2` |
| `puff` | `fx.Stage.burst2` |
| `2D dust` | `fx.Stage.burst2` |
| `spawn` | `sack.Spawns.add` |
| `pause` | `pages.Front.open` |
| `2D lamp` | `sack.Scene.light2` |

## First independent evaluation

| Query | Intended task | First three names | Hit |
|---|---|---|---|
| make a sprite | Put an image on a 2D entity. | `sack.SpriteGlaze` | no |
| follow the player | Keep the 2D camera aimed at a moving character. | `anim.State`, `cine.Cam3.follow`, `cine.Cam3.orbit` | no |
| camera shake | Briefly shake a camera after an impact. | `cine.Feel.shake_from`, `cine.show2`, `cine.show3` | yes |
| fit the camera | Fit a known play area into the window. | `sack.Camera2.fit`, `render.Shadows.fit` | yes |
| play a sound | Play a short sound once. | `sack.Audio.play`, `sack.Sound`, `sound.Asks.play` | yes |
| loop a sound | Repeat a sound until it is stopped. | `sound.Loop`, `sound.Clip.seamless`, `sound.Mixer.play` | yes |
| volume slider | Offer a slider that changes volume. | `gui.View.slider` | yes |
| keep best time | Save the lowest completion time. | none | no |
| spawn an enemy | Queue an entity with its components. | `sack.Spawns.add`, `sack.Spawns`, `sack.dump_world` | yes |
| remove an entity | Despawn an entity safely. | `sack.Save.keep_max`, `phys3.Part.stand_on`, `sack.arrangement_removed` | no |
| press a key | React once when a button is pressed. | `gui.Ui.action_anywhere`, `gui.View.controls`, `gui.View.key_field` | no |
| mouse position | Read the pointer position for gameplay. | `sack.Input.pressed` | no |
| pause the game | Open a pause or stop gameplay time. | `pages.Front.open`, `figure.Part.exchange`, `gui.Guest` | yes |
| load a level | Load a level from an asset file. | `worlds.open_file`, `clusters.build_while`, `inspect.BuildKind` | yes |
| open a door | Remove a tile's collision and shadow while keeping the floor. | `fx.Stage.burst_since` | no |
| fall through platform | Let a character drop through a one-way platform. | `phys2.Space.sweep` | no |
| draw a label | Draw readable text in the game UI. | `sack.Ctx.seen_camera` | no |
| change key bindings | Let the player rebind an action. | `sack.Input.rebind` | yes |
| controller vibration | Rumble a gamepad briefly. | none | no |
| save and continue | Save a complete run and resume it later. | `sack.Save.has_run`, `web.checkpoint` | no |

Rebinding, playing and looping sound, a volume slider, spawning, pause, level loading, fitting a camera and impact shake all lead somewhere useful. Natural phrasing still has gaps. A sprite query leads to a shader type; following a player yields a 3D camera when the intent is 2D; best time and controller vibration have no answer. Generic words can still combine across an unrelated description: removing an entity, opening a door, drawing a label and dropping through a platform fail this evaluation. The mouse result explains a click rather than giving the requested position, and testing for an existing run is not an answer to saving and continuing one.

## Validation

The changed package is `sack_tool`: its scoped run passed 200 tests, with one platform-specific skip. Each of three deliberate mutations (substring matching, ignored dimension and removed task priority) made its intended test fail. `python docs/api.py --check` passed, as did seven guide-page tests. The guide's own checker passed 30 programs with 50 tests, three window programs and five intended compiler refusals, using two lanes. No repository-wide verification was run; full verification remains for CI. The twenty-query evaluation invoked the built tool once per query in the engine checkout, in the frozen order, without builds or network access inside `find`.

## Method pass

The first twenty questions are now spent regression data. Their recorded intents are unchanged. Nineteen have a directly useful name or guide recipe among the first three; the camera-following intent behind `follow the player` remains a declared miss. A dimension-only `2D` question accepts a flat effect constructor rather than requiring the previous arbitrary burst target. All 41 newcomer cases still pass.

The eleven original misses fell into five kinds: unnecessary words in a natural question made all-word matching fail; inflections differed; author vocabulary such as vibration was absent from a callable name; relevant fields and guide recipes were not indexed; and broad comments or namespaces displaced the right result. The method now indexes whole public comments, signatures, public fields, guide sections and example-game comments. A small vocabulary was written by game genre, with general word-form rules. Ranking combines coverage, word rarity, literal and semantic name matches, nearby words, document length, task intent and guide use. A package name alone does not make every member a name match. Backend entries remain available below ordinary author tasks. The prototype copied a generated index into new games; the storage revision below replaces it. Older copies still use the Markdown fallback.

The next thirty queries and their intents were frozen before any further corpus inspection. Their first evaluation is **19 of 30**, below the requested stop threshold of 20 and the aim of 24. No method tuning followed this evaluation. The complete result follows. A weapon example without any hand/socket/link attachment was counted as a miss, even though its title mentions weapons. A collider exposing a bounce material and examples that explicitly demonstrate stairs count as useful answers.

| Query | Intended task | First three names | Hit |
|---|---|---|---|
| show health bar | Draw a meter for remaining health. | `gui.View.over`, `gui.View.meter`, `examples/gui_check` | yes |
| make enemy patrol | Move an enemy along a repeated route. | `docs/guide/characters.md#choosing-animation-by-where-the-character-should-go`, `nav.seek`, `docs/guide/characters.md#11-a-character-from-a-file` | no |
| shoot a bullet | Spawn and move a projectile. | none | no |
| collide with a wall | Stop motion against static geometry. | `docs/guide/terrain.md#a-terrain-source-larger-than-memory`, `phys2.Mover`, `examples/phys3_check` | yes |
| bounce a ball | Give a rigid body a bouncy collision material. | `examples/light_check`, `phys3.Collider`, `anim.Strand` | yes |
| drag a crate | Grab and move a physics object. | `docs/guide/physics.md#picking-up-a-crate`, `docs/guide/physics.md#a-body-that-floats`, `docs/guide/3d.md#10-a-small-game-in-3d` | yes |
| walk up stairs | Let a character mover climb small steps. | `examples/phys3_check`, `examples/walkers`, `examples/anim_check` | yes |
| connect two bodies | Join physics bodies with a constraint. | `phys3.Joint.hinge`, `phys2.Space.join_at`, `phys3.Space.join_at` | yes |
| drive a car | Use the engine's vehicle support. | `phys3.Space.drive`, `phys3.drive_cars`, `docs/guide/physics.md#driving-a-car` | yes |
| float on water | Apply buoyancy to a body. | `docs/guide/physics.md#a-body-that-floats`, `liquid.Matter.water`, `liquid.drop_liquid` | yes |
| play an animation | Advance a character or sprite animation. | `play.Place.flat`, `play.Place.pos`, `figure.step` | yes |
| switch animation state | Change a character animation when gameplay changes. | `docs/guide/browser.md#running-a-game-in-a-browser`, `sack.Schedule`, `gui.Texts` | no |
| load a character model | Bring in an animated character asset. | `figure.import`, `docs/guide/characters.md#choosing-animation-by-where-the-character-should-go`, `docs/guide/characters.md#11-a-character-from-a-file` | yes |
| attach a weapon | Make one entity follow another attachment point. | `examples/saltglass_fight`, `examples/saltglass` | no |
| face a target | Rotate a transform toward a point. | `sack.Camera3`, `nav.Senses.in_view`, `phys2.Joint.grab` | no |
| walk to destination | Move a character toward a chosen location. | `nav.seek`, `examples/web_programs_check`, `examples/web_solid_check` | yes |
| find a path around walls | Plan a route that avoids obstacles. | `nav.GridSearch.find`, `docs/guide/components.md#an-enemy-that-chases`, `docs/guide/menus.md#music-and-sounds-from-files` | yes |
| generate an island | Build terrain procedurally. | `docs/guide/terrain.md#a-terrain-source-larger-than-memory`, `examples/ground_follow_check`, `worlds.GroundStream.edit_version` | yes |
| paint ground textures | Choose or blend terrain surface materials. | `air.Passes.cloud_shade`, `docs/guide/3d.md#10-a-small-game-in-3d`, `air.CloudTextures.shade` | no |
| stream a large world | Load terrain or world cells as the camera moves. | `docs/guide/terrain.md#digging-and-painting-paged-ground`, `docs/guide/terrain.md#a-terrain-source-larger-than-memory`, `docs/guide.md#one-whole-moving-picture` | yes |
| create a menu | Build a screen of GUI controls. | `gui.View.button`, `pages.Front.open`, `sack.Aloud` | yes |
| set fullscreen | Request fullscreen window mode. | `sack.Window.fullscreen`, `platform.Window.set_fullscreen`, `docs/guide/saving.md#9-save-the-whole-run-and-go-on-later` | yes |
| change resolution | Adjust the rendering or window resolution. | `docs/guide/browser.md#running-a-game-in-a-browser`, `examples/ground_check` | no |
| show score text | Draw a numeric score on the HUD. | `sack.Ui.text`, `docs/guide.md#find-the-thing-you-want`, `sack.Scene.text` | yes |
| split screen players | Give local players separate camera views. | `sack.Views.is_split`, `sack.Views.split`, `fx.Stage.watch` | yes |
| checkpoint the game | Save a complete run for later resumption. | `worlds.GroundStream.open_saved`, `sack.Entities.save`, `sack.State.save` | no |
| rewind a recording | Inspect an earlier moment of recorded gameplay. | `vorbis.Decoder.rewind`, `net.Rules.rewind`, `net.Rules` | no |
| slow motion | Scale game time below normal speed. | `phys3.step_for`, `soft.step_for`, `phys2.step_for` | no |
| track frame time | Profile where a frame spends time. | `replay.Playback.seek_frame`, `replay.Playback.seek`, `air.Above.follow` | no |
| export for browser | Build a static web delivery. | `docs/guide/browser.md#running-a-game-in-a-browser`, `docs/guide/testing.md#find-out-what-a-game-does`, `examples/web_picture_check` | yes |

The remaining gaps are patrol routes, shooting a bullet, switching animation state, attaching a weapon, facing a target, painting terrain textures, display resolution, complete-game checkpoints, recording rewind, slow motion and frame-time profiling. These thirty are now spent data. There is no third evaluation round; further guide recipes are documentation work, and the next newcomer supplies the next independent measurement.

Method validation: 203 `sack_tool` tests pass, with one platform-specific skip. Five further deliberate mutations are caught: interior substring matching in the corpus ranker, missing plural normalization, missing vocabulary aliases, omitted guide sections and an index omitted from a new game. Six Python corpus tests pass. The API generator's check and the guide's marker/link checker pass. The unchanged guide programs retain the earlier full result of 30 programs, 50 tests, three window programs and five intended refusals. Full repository verification remains for CI.

## The index is a local cache

Review rejected the prototype's tracked and copied 6.3 MB JSON corpus. It and its Python generator are removed. A native builder reads the API references, current source comments, guide pages and example comments already present in the checkout. Only the small vocabulary source is added to a new game. `build/sack-find.json` is disposable and untracked. Its stamp includes input names, sizes and nanosecond modification times, including the builder and ranker. Added and deleted pages, source changes, a cut cache and an old cache version rebuild it. A cache that cannot be written does not prevent lookup.

The native builder was compared with the preserved measured corpus in ignored scratch: all 10,049 entries, every ranking field and all comment text apart from surrounding whitespace agree. The regression results and recorded first independent score therefore remain 41/41, 19/20 spent questions and 19/30 untouched questions. No new scoring round was performed. A same-size edit with a changed filesystem modification time was also exercised through the real command and rebuilt its cache.

Each timing sample is the whole built native command on Windows, including process startup and output capture. Five existing questions (`remove tile`, `mouse position`, `camera shake`, `load a level`, `2D lamp`) were run in that order, first with only the search cache removed, immediately followed by the same question from cache. That sequence was repeated three times: 15 samples per condition. Operating-system file caches were warm; this is not a cold installation or compiler build.

| Condition | Minimum | Median | Maximum | Target |
|---|---:|---:|---:|---:|
| First use, search cache absent | 1.038 s | 1.212 s | 1.544 s | under 3 s |
| Unchanged inputs, cached | 0.181 s | 0.224 s | 0.323 s | under 0.5 s |

Storage validation: 207 `sack_tool` tests pass, one platform-specific skip. Three additional deliberate breaks are caught: ignoring the source stamp, truncating declarations at blank lines, and accepting an obsolete cache format. The API check and guide marker/link check pass. The guide programs are unchanged, so their earlier full result is reused.

## Recipes after the evaluation

The thirty questions are spent. Ten misses describe existing capabilities that now have short checked guide recipes with author-worded search hints, kept in `<!-- find: ... -->` comments:

| Task | Guide page |
|---|---|
| Patrol a repeated route | [Components](../../guide/components.md#patrol-a-route) |
| Shoot an ordinary bullet entity | [Components](../../guide/components.md#shoot-a-bullet) |
| Switch an animation clip with gameplay | [Characters](../../guide/characters.md#switch-the-animation-with-gameplay) |
| Draw a weapon at an animated hand | [Characters](../../guide/characters.md#a-weapon-in-a-hand) |
| Face a target | [3D](../../guide/3d.md#face-a-target) |
| Paint a terrain material | [Terrain](../../guide/terrain.md#paint-a-terrain-material) |
| Request a window size | [Menus](../../guide/menus.md#choose-the-window-size) |
| Keep and resume a full-run checkpoint | [Saving](../../guide/saving.md#9-save-the-whole-run-and-go-on-later) |
| Go backward in a recording | [Testing](../../guide/testing.md#go-back-in-a-recording) |
| Read CPU frame measurements | [Testing](../../guide/testing.md#measure-a-frame) |

A single speed setting for the whole game clock, fixed steps, physics, effects and animation was absent at the original method handover. The coordinator supplied it separately, and the joined base now includes [slow motion and hit stop](../../guide/components.md#slow-motion-and-a-hit-stop). Per-system time steps and animation speeds already existed. GPU pass timing is not implemented; the frame recipe explicitly reports CPU costs.

The ten affected guide programs compile and pass 12 tests. One batched mutation run broke each recipe's essential operation; all ten changes produced their intended assertion failure. This documentation work was not followed by another search-scoring round.

The remaining numbered repairs and their final validation are recorded in [the repair handover](author-usability-repairs.md).
