// Empties the dispatches of `sort.slang`.
#include "sdl.slangh"
COMPUTE_WRITE(RWStructuredBuffer<uint>, tiles, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void sort_clear_cs(uint3 id : SV_DispatchThreadID) { tiles[id.x] = id.x % 4 == 1 || id.x % 4 == 2 ? 1 : 0; }
