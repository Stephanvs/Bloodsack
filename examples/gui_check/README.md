# gui_check

A small harbour game that is mostly screens. It shows how a game uses `engine/gui`, and it measures the package.

| File | What it shows |
|---|---|
| `first.blood` | The smallest game with a screen. Start from this one |
| `menu.blood` | The whole main menu, with a question before leaving |
| `pages.blood` | Settings with tabs, an inventory with a crate, and a score display |
| `game.blood` | The world, the messages, and what each one does |
| `words.blood` | The texts in English, German, Greek, Russian and Hebrew |
| `labels.blood` | Names and health bars over boats, with the health of the module `harm` |
| `play_tests.blood` | A gamepad that walks through all of it |
| `fit.blood` | Looks for a text that does not fit, in 5 languages on 6 screens |

[`pictures/screens.png`](pictures/screens.png) shows every screen in the three built-in themes.

## Commands

Run them from the repository root.

```sh
blood run --release gui_check.main -- pictures DIR   # every screen in every theme, as PNG files
blood run --release gui_check.main -- quality        # layout, focus, contrast, fit, letters, time
blood run --release gui_check.main -- frames         # only the time of a frame
blood bench -k gui.                                  # the same frame as a benchmark
```

## The browser reference

`flex_reference.blood` holds 320 random flex trees and where Microsoft Edge 159 puts their 3,463 boxes. `reference/flex.html` builds them from a seed, and `reference/make.sh` runs the browser without a network. The trees leave out what the layout does differently on purpose: padding on a box that takes a share.

## The renderer

`canvas.blood` draws a `gui.Picture` one pixel at a time on the CPU. It is slow, and it is the plain meaning of every draw, so a shader can be compared with it. `scene.blood` shows the same picture through `cx.scene`, which has neither letters nor round corners.

## The numbers on 2026-12-30

Measured on a Ryzen 9 5950X at full load from other work, so the times are upper bounds. Each time is the middle one of three runs.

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
| A frame of 1,001 boxes | 230 us, 1 allocation | lower |
| A frame of 11,002 boxes, 1,000 of them new numbers | 5.8 ms, 1 allocation | lower |
