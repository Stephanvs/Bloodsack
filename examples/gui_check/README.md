# gui_check

A small harbour game that is mostly screens. It shows how a game uses `engine/gui`, and it measures the package.

| File | What it shows |
|---|---|
| `first.blood` | The smallest game with a screen. Start from this one |
| `menu.blood` | The whole main menu, with a question before leaving |
| `pages.blood` | Settings with tabs, the page on which players choose their buttons, an inventory with a crate, and a score display |
| `game.blood` | The world, the messages, and what each one does |
| `words.blood` | The texts in English, German, Greek, Russian and Hebrew |
| `labels.blood` | Names and health bars over boats, with the health of the module `harm` |
| `around.blood` | The pages of `engine/pages` as a game gets them that says nothing about their look |
| `play.blood` | `main` for playing it in a window |
| `play_tests.blood` | A gamepad that walks through all of it |
| `fit.blood` | Looks for a text that does not fit, in 5 languages on 6 screens |

[`pictures/screens.png`](pictures/screens.png) shows every screen in the three built-in themes, [`pictures/pages.png`](pictures/pages.png) the pages of `engine/pages`, and [`pictures/players.png`](pictures/players.png) those of a game for several.

## Commands

Run them from the repository root.

```sh
blood run gui_check.play.main                        # play it in a window
blood run --release gui_check.main -- card DIR       # every screen from the graphics card, compared with the CPU
blood run --release gui_check.main -- load DIR       # what 500 widgets cost, on both backends
blood run --release gui_check.main -- pictures DIR   # every screen in every theme, as PNG files
blood run --release gui_check.main -- pages DIR      # the pages of `engine/pages` in every theme, and on a phone
blood run --release gui_check.main -- quality        # layout, focus, contrast, fit, letters, time
blood run --release gui_check.main -- frames         # only the time of a frame
blood bench -k gui.                                  # the same frame as a benchmark
```

## The browser reference

`flex_reference.blood` holds 320 random flex trees and where Microsoft Edge 159 puts their 3,463 boxes. `reference/flex.html` builds them from a seed, and `reference/make.sh` runs the browser without a network. The trees leave out what the layout does differently on purpose: padding on a box that takes a share.

## The renderer

`engine/screen` draws a `gui.Picture` on the graphics card. `canvas.blood` draws the same one pixel at a time on the CPU. It is slow, and it is the plain meaning of every draw, so `card_tests.blood` compares the two on Direct3D 12 and on Vulkan, at three scales of the display.

A channel may differ by 3 of 255. Both sides round to a byte after every layer, and a card may be off by a part of a step each time. Both draw over a light green ground, because the shadow of a text does not show on black.

## The numbers on 2026-12-30

Measured on a Ryzen 9 5950X and an NVIDIA RTX 3090 at full load from other work, so the times are upper bounds. Each time is the middle one of three runs.

| Measure | Value | Better is |
|---|---|---|
| Trees that differ from the browser by more than 0.05 px | 0 of 320, worst 0.029 px | lower |
| Ways between two widgets that do not exist | 0 of 204,220 | 0 |
| Presses on the shortest way | 2.484 | lower |
| Ways on which pressing towards the goal arrives | 0.836 | 1 |
| Presses of that player for each one of the shortest way | 1.255 | 1 |
| Contrast, as a part of what WCAG 2.2 asks, for the worst pair | 1.077 | above 1 |
| Texts that do not fit, 5 languages on 6 screens | 0, and 0 with letters 1.5 times as large | 0 |
| Mean error of a letter's pixels at 14, 19 and 56 px | 0.028, 0.019, 0.008 | lower |
| First use of a letter | 657 us | lower |
| Largest difference between the card and the CPU, 18 screens on 2 backends | 3 of 255 | lower |
| 500 widgets at 1920 x 1080, all in sight: build, place and paint on the CPU | 0.9 ms | lower |
| The same: lending it to the renderer | 0.03 ms | lower |
| The same: the pass, on the CPU and on the GPU | 0.26 ms and 0.09 ms | lower |
| A frame of 1,001 boxes | 230 us, 1 allocation | lower |
| A frame of 11,002 boxes, 1,000 of them new numbers | 5.8 ms, 1 allocation | lower |
