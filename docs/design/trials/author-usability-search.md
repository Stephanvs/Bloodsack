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
| `2D` | `fx.Stage.burst2` |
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
