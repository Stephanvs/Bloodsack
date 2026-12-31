// Which blocks of the mask hold anything that stops light.
#include "cells.slangh"
COMPUTE_SAMPLED(Sampler2D, casters, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, bits, 0);
COMPUTE_FRAME;
COMPUTE_UNIFORM(Space, space, 1);

#ifdef SACK_WGSL
// Slang cannot translate an InterlockedOr on a plain workgroup uint to WGSL.
// Every lane writes its own word; the first lane gathers the same two bitsets.
groupshared uint occupied[64];
#else
groupshared uint low, high;
#endif

// One group for each patch, and one thread for each block.
[shader("compute")]
[numthreads(8, 8, 1)]
void blocks_cs(uint3 group : SV_GroupID, uint3 id : SV_GroupThreadID)
{
#ifndef SACK_WGSL
    if (all(id.xy == 0)) low = high = 0;
    GroupMemoryBarrierWithGroupSync();
#endif
    uint2 cell = group.xy * 64 + id.xy * 8;
    float most = 0;
    // Each read takes the four cells around a corner. Five by five of them are the block and the cells beside it.
    for (uint y = 0; y < 5; y++) for (uint x = 0; x < 5; x++) most = max(most, casters.SampleLevel((cell + uint2(x, y) * 2) / float2(space.cells), 0).r);
    uint b = id.y * 8 + id.x;
#ifdef SACK_WGSL
    occupied[b] = most > 0 ? 1u : 0u;
#else
    if (most > 0) { if (b < 32) InterlockedOr(low, 1u << b); else InterlockedOr(high, 1u << (b - 32)); }
#endif
    GroupMemoryBarrierWithGroupSync();
    if (all(id.xy == 0) && all(cell < space.cells)) {
#ifdef SACK_WGSL
        uint low = 0, high = 0;
        for (uint k = 0; k < 32; k++) { low |= occupied[k] << k; high |= occupied[k + 32] << k; }
#endif
        uint at = patch_at(space, cell);
        bits[at] = low;
        bits[at + 1] = high;
    }
}
