// One thread owns each cell. The four quadrants run in order, so no atomics are needed.
#include "transport.slangh"
COMPUTE_READ(StructuredBuffer<float4>, fluence, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, sum, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void transport_sum_cs(uint3 id : SV_DispatchThreadID)
{
    uint n = transport.side;
    if (id.x >= n * n) return;
    uint x = id.x % n, y = id.x / n;
    int2 at = unturned(int2(x, y));
    uint i = at.y * n + at.x;
    float3 light = x + 1 < n ? fluence[y * (n + 1) + x + 1].rgb / TAU : 0;
    sum[i] = float4((transport.quadrant == 0 ? 0 : sum[i].rgb) + light, 0);
}
