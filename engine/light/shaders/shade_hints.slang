#include "output.slangh"
#include "pass.slangh"
#include "shade_hints.slangh"
COMPUTE_FRAME;

struct Mine { uint4 count; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_READ(StructuredBuffer<uint>, last, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, next, 0);

// The ray dispatch reads only last. Its atomics merge into this aged copy, never into its own input.
[shader("compute")]
[numthreads(256, 1, 1)]
void shade_hints_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x < mine.count.x) next[id.x] = older_hint(last[id.x]);
}
