# Selected browser programs

An ordinary imported-model Play title followed by six film and AA changes on N. The assets are byte-identical copies of the small original generated fixtures in `examples/web_solid_check/assets` (made by that example's `make.py`). The ordinary build copies this example's adjacent asset folder. Choice 0 has plain film and edges off, 1 enables the full film and filter AA, 2 uses 4x MSAA, 3 uses temporal AA, 4 switches to low reflections, 5 disables effects, and 6 reuses the already prepared filter/full-film choice.

`tools/web/selected-programs-prove.mjs` holds real asynchronous pipeline completions during the new choices, checks that complete game pictures and updates continue, releases the programs, then checks the applied passes. This tests browser delivery and scheduling; it does not measure unmodified startup speed.
