# The first visible edits

After the [move-only delivery](guide-first-hour-move.md), the entry page begins with making and seeing a game. Its next steps change the basket to orange, choose 8 metres per second instead of 15.5, and add a yellow circle. Each says what should appear. One 480 by 270 software-rendered picture shows those exact edits; it is 5,397 bytes. The entry page is 151 physical lines before adding the ready-made catalogue.

A complete moving-dot program then shows `start`, `fixed_update` and `draw`, without introducing a custom system trait first. Its two tests check movement, the visible colour and the normal game consistency contract. The seven language rules and topic links follow the first edits.

The longer project, cache, loading-page and command explanations remain on the testing page; the manifest explanation remains on the components page. This edit leaves the original fenced examples alone. The move-only proof preserves all 50 byte-identically; the integrated guide later receives the joined tile-collision recipe described below. Four original prose or heading blocks were intentionally replaced:

| Removed or rewritten block | Because |
|---|---|
| The opening paragraph beginning "This guide is for a person or a coding agent" | The opening now leads with a running game and visible edits; the old explanation described one large page and test files before showing anything |
| "In the root of the engine's repository:" | The setup now explicitly says to have Blood installed and start in the engine's folder |
| The tools README paragraph ending "The programs below need none of that" | Programs now live on linked topic pages; that pointer was updated where the paragraph moved |
| "What you need" | The entry page now names its remaining material "Seven Blood rules"; the package and manifest paragraphs moved intact |

The first-hour picture and edit checks used a real project made by `sack new` from the multipage tool. Only the three documented game-source edits were applied. Its four original tests and [one additional witness](guide-first-hour/edits_tests.blood) passed. The witness checks 8 metres per second, four metres travelled in half a second, the orange basket and the yellow circle at the promised position. To reproduce it, make a project named `guide_first_hour_copy`, apply those three edits, and copy the witness into its `game` folder. [The picture recording](guide-first-hour/play.txt) includes its own 480 by 270 view. Run `sack shot --replay play.txt` from inside that project; `--size` must not override a recording's view.

The generated project already uses typed `keep_max` in both starter variants. Neither starter has an effect stage, so `for_picture` would add an unused dependency. Their independent models have no common local drawing frame to simplify with `scene.at`. Explicit handovers remain only in compatibility or standalone renderer tests where their behaviour is what is being tested.

Validation for this slice: the new guide program passed its two tests; the edited real game passed all five tests; seven Python guide checks, marker/link checks, API and diff checks pass. The picture used the software renderer, with no window, audio device or GPU. The prior move's separate conservation check remains reproducible with its commit reference. Full repository and platform verification remain pending CI.

At final integration, joined work deliberately replaces the file-level example's static `harden` system with `stand_on_tiles` so collision follows map edits. Consequently 49 of the historical 50 fenced blocks remain byte-identical in the final tree. This is an upstream API migration, separate from the move's exact conservation proof. The first-hour work neither restores the obsolete recipe nor silently counts it as unchanged.
