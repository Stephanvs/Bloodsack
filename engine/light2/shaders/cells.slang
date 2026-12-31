// Which blocks of the mask hold anything that stops light.
#include "cells.slangh"
COMPUTE_SAMPLED(Sampler2D, casters, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, bits, 0);
COMPUTE_FRAME;
COMPUTE_UNIFORM(Space, space, 1);

groupshared uint low, high;

// One group for each patch, and one thread for each block.
[shader("compute")]
[numthreads(8, 8, 1)]
void blocks_cs(uint3 group : SV_GroupID, uint3 id : SV_GroupThreadID)
{
    if (all(id.xy == 0)) low = high = 0;
    GroupMemoryBarrierWithGroupSync();
    uint2 cell = group.xy * 64 + id.xy * 8;
    float most = 0;
    // Each read takes the four cells around a corner. Five by five of them are the block and the cells beside it.
    for (uint y = 0; y < 5; y++) for (uint x = 0; x < 5; x++) most = max(most, casters.SampleLevel((cell + uint2(x, y) * 2) / float2(space.cells), 0).r);
    uint b = id.y * 8 + id.x;
    if (most > 0) { if (b < 32) InterlockedOr(low, 1u << b); else InterlockedOr(high, 1u << (b - 32)); }
    GroupMemoryBarrierWithGroupSync();
    if (all(id.xy == 0) && all(cell < space.cells)) {
        uint at = patch_at(space, cell);
        bits[at] = low;
        bits[at + 1] = high;
    }
}
