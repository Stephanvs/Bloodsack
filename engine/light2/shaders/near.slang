#include "output.slangh"
// How near and how far the nearest thing is around each way. Where all of it is farther than a place, that place is in full light, and
// where all of it is nearer, in full shadow. Only between them has a shader to look closer.
#include "cells.slangh"
#include "row.slangh"
#ifdef SACK_WGSL
COMPUTE_READ(Texture2D<float2>, ways, 0);
#else
COMPUTE_SAMPLED(Sampler2D, ways, 0);
#endif
COMPUTE_READ(StructuredBuffer<Row>, rows, 1);
COMPUTE_OUTPUT_2D(float4, around, 0, "rgba16f");
COMPUTE_FRAME;
COMPUTE_UNIFORM(Space, space, 1);

float way_of(uint k, uint row) {
#ifdef SACK_WGSL
    return ways.Load(int3(k % WAYS, row, 0)).r;
#else
    return ways.SampleLevel((float2(k % WAYS, row) + 0.5) / float2(WAYS, MOST_ROWS), 0).r;
#endif
}

// Each group reads its 64 ways and those beside them, in blocks of 8.
static const uint BLOCKS = 8 + 2 * WINDOW / 8;
groupshared float2 blocks[BLOCKS];

[shader("compute")]
[numthreads(64, 1, 1)]
void near_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint lane : SV_GroupIndex)
{
    uint row = id.y;
    if (lane < BLOCKS) {
        float2 b = float2(1e9, -1e9);
        for (uint k = 0; k < 8; k++) {
            float w = way_of(group.x * 64 + WAYS - WINDOW + lane * 8 + k, row);
            b = float2(min(b.x, w), max(b.y, w));
        }
        blocks[lane] = b;
    }
    GroupMemoryBarrierWithGroupSync();
    if (row >= space.rows) return;
    // The windows go by whole blocks, so they are up to 7 ways wider on one side.
    float2 all_ = float2(1e9, -1e9), slit = all_;
    for (uint k = 0; k <= 2 * WINDOW / 8; k++) {
        float2 b = blocks[min(lane / 8 + k, BLOCKS - 1)];
        all_ = float2(min(all_.x, b.x), max(all_.y, b.y));
        if (k >= (WINDOW - SLIT) / 8 && k <= (WINDOW + SLIT) / 8) slit = float2(min(slit.x, b.x), max(slit.y, b.y));
    }
    // As parts of the range, which 16 bits hold well enough for this. Rounded so that neither ever says too much.
    float far = max(rows[row].far, 1e-3);
    COMPUTE_STORE(around, id.xy, float4(all_, slit) / far * float4(0.999, 1.001, 0.999, 1.001));
}
