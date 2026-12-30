// Empties the counters after `clear.slang` has read them.
#include "common.slang"
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void reset_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x == PRESSURE || id.x == COARSE_FRAMES) return;
    // The second and third word of a dispatch are 1.
    tally[id.x] = id.x < DRAWS * 4 && (id.x % 4 == 1 || id.x % 4 == 2) ? 1 : 0;
}
