# Lose the graphics card for real

`gpu.Losing` pretends that the card is lost, and every test of the engine uses it. This folder takes the card away for real, to prove that SDL, Direct3D 12 and the driver behave as the engine expects. From the workspace root, on Windows:

```sh
sh engine/platform/lose/lose.sh
```

It needs clang and the Windows SDK. It takes about half a minute, and a hidden window opens a few times.

**What it does to your computer.** It removes the Direct3D 12 device of the test's own process, with `ID3D12Device5::RemoveDevice`. That is what Windows does to every program when the driver starts again, but here only the test loses its card. The driver goes on, and no other program should notice. All the same, save your work first: this walks through the rarest code of a graphics driver. The script ends with the lines that the driver wrote in the system's log meanwhile. There should be none.

## What it proves

The tests are in [`real_loss_tests.blood`](../real_loss_tests.blood). Without the script they do nothing.

- **A list of work goes on after the loss.** The card is taken away between two calls, right before uniform data, `make_mips` or `blit`. SDL 3.4.22 ends the program in all three when the call reaches it. `Careful` keeps the call away, and `submit` tells of the loss.
- **Nothing is left behind.** Direct3D 12 never opens the card again while the program still holds anything of the lost device. The library counts what is left of it after the engine closed it, and that must be nothing.
- **A game goes on.** It loses the card three times and must end with the same picture, to the last bit, as a run that lost nothing.

`LOSE_AT=1..40 sh engine/platform/lose/lose.sh` plays the game once for each of these numbers instead. The engine asks the card before every list, uniform, mip and blit, and the card goes right before the question with that number. A run takes about four seconds. The game asks 12 times while it starts and then about 13 times in a frame.

To see the crash itself, take `ask(book, c)` out of `Careful.make_mips` in [`careful.blood`](../careful.blood) and run the script again. `make_mips` only crashes when SDL made its pipeline for that format before the loss, so the test uses the format once before.

## How it works

`lose.c` becomes a small library outside the repository. The environment variable `LOSE_DLL` names it. A test loads it with `SDL_LoadObject` and has SDL call `lose_now` and `count_left`. Nothing of this is in a game: the bindings are in the test file, and the library is deleted at the end.
