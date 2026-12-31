# The menu voice

Windows reads plain text into a memory stream. Only the host sends those samples to its sound device, with the speech volume, master volume and mono setting. All Windows calls are in [windows.blood](windows.blood); [api.md](api.md) lists the narrow named interface.

Other hosts need nothing. They behave as if reading were off. A test asks `t.said()` without a voice or sound device. A missing voice never substitutes another language. The settings explain how the player can add one.

For the owner to listen, from the workspace root: `blood run aloud.main`. It reads a page, moves the focus three times and shows a toast, then ends. **This command makes sound. An agent must not run it on the owner's computer.** It does not start or change Narrator.
