# First-game names and the first hour

This is a deliberate rehearsal of likely mistakes after the newcomer trial. It is not a new blinded trial or a measured improvement to the earlier scores. Ten tasks were chosen before execution, with three wrong forms each. All 30 correct controls compiled first with Blood 0.0.30; all 30 wrong forms were then refused. The [full record](guide-first-hour/guesses.json) keeps each wrong program, correct control, exact compiler answer, ownership and assessment. JSON escapes preserve the punctuation and replacement characters that the compiler printed. Scratch paths were replaced by guide-relative paths.

The assessment is strict: **6 answers lead directly onward, 17 are partial and 7 are misleading**. Yes means the answer supplies the needed field, argument type or call convention. Partial means it locates the problem without giving the intended engine name. Misleading means it proposes a different operation or unrelated name. These are editorial assessments, not task-completion measurements.

| Task | Wrong guess | Actual compiler answer, shortened | Led onward? |
|---|---|---|---|
| movement | `Transform2.position` | No position field; lists pos and rotation. | yes: Names pos directly. |
| movement | `Velocity2.speed` | No speed field; lists linear. | yes: Names linear directly. |
| movement | `sack.move` | move is an ownership keyword; use r#move. | misleading: Suggests an escaped ownership keyword rather than move2 or move3. |
| picture and model files | `Image.load` | Dump takes mut; add mut at the call. | misleading: Resolves saved-state decoding and asks for mut on the filename. |
| picture and model files | `Model.from_file` | No trait impl providing from_file. | partial: Refuses from_file without naming the path constructor. |
| picture and model files | `Scene.draw_model` | No draw_model method. | partial: Names the missing method but not Scene.model. |
| sound | `Sound.load` | Unsupported construct: ambiguous_impl. | misleading: ambiguous_impl gives no file or audio direction. |
| sound | `Ctx.sound` | No sound field; lists the first three of 23 fields. | partial: The truncated Ctx fields do not include audio. |
| sound | `Audio.play with a filename string` | Expected sack.Sound, found str. | yes: Names Sound as the required type. |
| click | `Input.clicked` | No clicked method. | partial: No pressed replacement is offered. |
| click | `Button.LeftMouse` | No LeftMouse variant; lists the first three of 79. | partial: The truncated list omits MouseLeft. |
| click | `Input.mouse_position` | No mouse_position method. | partial: No pointer field is offered. |
| screen text | `Scene.text without a world position` | Expected four arguments, got two. | partial: Arity is explained, but screen text belongs to scene.ui. |
| screen text | `Ctx.ui` | No ui field; lists the first three of 23 fields. | partial: The truncated Ctx fields do not lead to scene.ui. |
| screen text | `Ui.label` | No label method. | partial: No text replacement is offered. |
| kept score | `Save.set` | No set method. | partial: No write replacement is offered. |
| kept score | `Save.keep_best` | No keep_best method. | partial: Neither keep_min nor keep_max is offered. |
| kept score | `Save.read with a default parameter` | Expected two arguments, got three. | partial: Arity alone does not show the Option/default form. |
| chasing enemy | `nav.chase` | nav is unbound. | misleading: Calls nav unbound although the seek control compiles. |
| chasing enemy | `nav.follow as a direct chasing velocity` | Expected four arguments, got three. | partial: follow has a different purpose; the arity answer does not lead to seek. |
| chasing enemy | `Walker.set_target` | No set_target method. | partial: No go replacement is offered. |
| level file | `worlds.load_file` | worlds unbound; suggests GltfWriter.words or Id.world. | misleading: The words/world suggestions are unrelated to opening a level. |
| level file | `sack.Level` | Suggests assets.Level, nav.Level or std.log.Level. | misleading: Unrelated Level types are suggested instead of sack.Asset. |
| level file | `worlds.open_file with a filename string` | Expected sack.Asset, found str. | yes: Names Asset as the required type. |
| lamp | `Light.point` | No trait impl providing point. | partial: No lamp replacement is offered. |
| lamp | `Scene.lamp` | No lamp method. | partial: No Scene.light replacement is offered. |
| lamp | `Scene.light takes the place before the light` | Expected sack.Light, found sack.Transform3. | yes: Names the expected Light type at the swapped argument. |
| menu button | `gui.Button is a widget constructor` | Struct Button needs braces. | misleading: Directs construction of button style data instead of View.button. |
| menu button | `Ui.button` | No button method on Ui. | partial: Does not lead from Ui to the lent View. |
| menu button | `button uses on_click instead of a message` | Expected enum Ask; pass a plain positional argument. | yes: Asks for a plain positional enum message. |

All diagnostic wording above belongs to Blood and remains unchanged. The misleading ownership-keyword suggestion, Dump.load resolution, ambiguous_impl, unbound namespace answers, unrelated Level suggestions and Button-style constructor advice are compiler findings. Bloodsack adds a separately labelled lookup line to engine-name compiler failures in check, run, play, profile and shot. It does not replace the compiler's words.

`sack find WORD` reads local API comments and a small source-generated example index. The index is copied by `sack new` and includes optional-package examples before their code is added. Every result supplies its public name and explanation; source-authored `Try:` lines supply short examples, and other names point to `blood show NAME`. Names and descriptions are matched without a compiler or network call. The original source folder is optional. Purpose matching prefers examples, so `button` begins with `gui.View.button`, rather than the style struct `gui.Button`. Source comments for all ten tasks and the guide's first-game table provide the next step. A complete checked chasing recipe covers seek, velocity, stopping and drawing.

The guide's ready-made table comes from the effect library, SMALL_SOUNDS, Model constants, Shape2 constructors, Page variants and View widget methods. `docs/guide.py` compares it with source; `docs/ready.py` regenerates it. Drift tests cover a new effect, a missing declared effect, new pages/widgets and removed markers. `docs/api.py --check` also checks the copied purpose index against its source comments.

Commands about a project now share the existing project dispatcher. The leading root works for run, add, shot, check, pack, profile, design, build, test, play, bake, terrain and shaders. The caller stays in place and the target owns relative recording and output paths. The test names every required command independently of the dispatch list and covers spaced/absolute/trailing-slash paths, output arguments and exit status. Existing package arguments and the explicit shaders-install subcommand retain their meaning.

The [first visible edits](guide-first-hour.md) use a real generated game. Timings in the entry page are estimates, not a timed novice result: about a minute for setup, a minute or two for the initial native build on a typical development computer, longer on slower machines, and seconds for warm edits. Initial Blood tool compilation precedes Sack's progress reporting. Each edit says what the reader should see. The original guide moved first with separate conservation evidence, before the opening changed.

Both starter variants already use keep_max. They have no effect stage needing for_picture, and no shared local model frame that benefits from scene.at. No steering rule was changed. Full repository and platform verification remain pending CI.

## Command evidence

A real game from `sack new` contained all 12 guide files, including the picture, byte-identical to their source, plus the generated purpose index. With BLOODSACK pointing at an unavailable engine, smoke, chase, save and button returned their intended names and examples in 34 to 41 milliseconds per process on this computer. The game had no nav package. These are lookup timings, not build or novice-task timings.

`shot PROJECT --replay play.txt --png ABSOLUTE` produced a picture from the edited real game; its project-relative recording was found. `design PROJECT` returned the basket/star design successfully. Its output names World rather than the project's namespace; an initial witness expected the namespace, so that assertion was corrected without repeating the successful design command. A deliberate Sound.load error through `check PROJECT --quick` preserved ambiguous_impl and added the separate lookup hint; the temporary source was then removed.

Eight focused tool tests passed. Disabling description matching caused two lookup tests to fail; omitting shot from project dispatch caused both project tests to fail. Both mutations were restored. Twelve Python guide/catalogue tests passed. The new chase program passed its two tests; the short opening box/lamp and kept-score programs passed their two tests. The latter uses `cx.save`, because Save itself has a sealed constructor. The earlier moving picture and edited starter checks remain recorded separately. Final integration results are recorded in the handover; full CI remains pending.

## Final integration

The final base is joined commit `9caaee50c0c4b58205c40da6adeaae307d62f9178cebb15607e35046491891c9`. The requested whole-workspace `blood check` passes there. The complete tool package passed 196 tests, with one Linux-only skip and zero refusals, before the final ground-only base update; that update leaves the tool sources unchanged. The first package run had also passed all 196 cases, but a concurrent build superseded its selection; the clean result comes from a serialized rerun.

After the final rebase, API/index generation checks, the source catalogue, all 12 Python tests, guide markers and offline links pass. The guide contains 30 programs, three window programs and five compiler-refusal cases. A fresh game contains all 12 guide files and the purpose index byte-identically, includes the lookup instructions, and resolves all four requested purposes with its original engine unavailable. Those final lookup processes took 33 to 48 milliseconds here. The historical move proof still passes independently. Full verification and platform checks remain pending CI.
