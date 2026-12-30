// Empties the counters after `clear.slang` has read them.
#include "common.slang"
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void reset_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x == PRESSURE || id.x == COARSE_FRAMES) return;
    // The dispatches over lists are rows of `SIDE` groups, and those over instances are one row.
    uint3 none = id.x < ROOTS * 4 ? uint3(SIDE, 0, 1) : uint3(0, 1, 1);
    tally[id.x] = id.x < DRAWS * 4 && id.x % 4 != 3 ? none[id.x % 4] : 0;
}
