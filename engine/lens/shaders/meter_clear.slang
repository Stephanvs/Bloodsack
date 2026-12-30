#include "sdl.slangh"
COMPUTE_WRITE(RWStructuredBuffer<uint>, counts, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void meter_clear_cs(uint3 id : SV_DispatchThreadID) { counts[id.x] = 0; }
