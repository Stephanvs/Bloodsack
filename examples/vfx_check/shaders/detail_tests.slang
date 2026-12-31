// Measures the actual shader's smoke-detail mean over a large fixed region.
#include "sdl.slangh"
#include "../../../engine/vfx/shaders/exact.slang"
#include "../../../engine/vfx/shaders/detail.slangh"
COMPUTE_WRITE(RWStructuredBuffer<uint>, sums, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void detail_mean_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= 262144) return;
    float3 p = float3(i & 63, (i >> 6) & 63, i >> 12) * 0.371 + float3(123.4, 456.7, 890.1);
    float d = puff_detail(p, 2.6);
    InterlockedAdd(sums[i & 3], uint(d * 4096 + 0.5));
    InterlockedMin(sums[4], asuint(d));
    InterlockedMax(sums[5], asuint(d));
}
